# coding=UTF-8
# Author:Gentlesprite
# Software:PyCharm
# Time:2025-1-24 21:27:00
# File:bot.py
import os
import copy
import asyncio
import datetime
import calendar
import threading

from functools import partial
from dataclasses import dataclass
from abc import (
    ABC,
    abstractmethod
)
from typing import (
    List,
    Dict,
    Union,
    Optional,
    Callable
)

import pyrogram
from pyrogram.types.messages_and_media import (
    ReplyParameters,
    LinkPreviewOptions
)
from pyrogram.handlers import (
    MessageHandler,
    CallbackQueryHandler
)
from pyrogram.errors import (
    RPCError,
    FloodWait,
    FloodPremiumWait,
)
from pyrogram.errors.exceptions.bad_request_400 import (
    QueryIdInvalid,
    MessageNotModified,
    AccessTokenInvalid
)
from pyrogram.types.bots_and_keyboards import (
    BotCommand,
    CallbackQuery
)

from trmd import (
    __version__,
    __copyright__,
    __license__,
    log,
    console,
    VERSION_SEMVER,
    SOFTWARE_SHORT_NAME
)
from trmd.remote import rc
from trmd.notice import NoticeHub
from trmd.parser import PARSE_ARGS
from trmd.config import GlobalConfig
from trmd.path_tool import safe_scan_directory_file
from trmd.stdio import (
    MetaData,
    ConnectionStatus
)
from trmd.task import (
    DownloadTask,
    UploadTask
)
from trmd.utils import (
    is_docker,
    rich_text,
    parse_link,
    safe_index,
    attach_task,
    check_update,
    safe_message,
    resolve_chat_id,
    normalize_msgid,
    is_allow_upload,
    get_valid_chat_id,
    format_limited_text,
    parse_task_callback,
    extract_message_text,
    is_production_environment
)
from trmd.enums import (
    Issues,
    WebMeta,
    BotButton,
    BotMessage,
    NoticeType,
    BotStepText,
    UploadStatus,
    DownloadType,
    KeywordFilter,
    BotStepKeyword,
    BotCommandText,
    BotCallbackText,
    DateRangeFilter,
    CalenderKeyboard,
    BotCallbackPrefix,
    DownloadTypeFilter
)


class Bot:
    BOT_NAME: str = 'TRMD_BOT'
    # 旧版kurigram(2.2.26及更早)的dispatcher没有_groups_lock,用它兜底保护自建的
    # groups写入。放在类属性而非实例属性:threading.RLock不可pickle,若进__dict__
    # 会让Bot实例无法pickle/deepcopy;类属性不随实例序列化,反序列化后仍可用,
    # 且多个Bot实例共享同一把锁,对同一dispatcher的并发写才是互斥的。
    _fallback_groups_lock = threading.RLock()
    COMMAND_STEPS: dict = {
        BotCommandText.DOWNLOAD[0]: (
            BotStepText.DOWNLOAD_LINK,
        ),
        BotCommandText.DOWNLOAD_CHAT[0]: (
            BotStepText.DOWNLOAD_CHAT_LINK,
        ),
        BotCommandText.UPLOAD[0]: (
            BotStepText.UPLOAD_PATH,
            BotStepText.UPLOAD_TARGET,
        ),
        BotCommandText.UPLOAD_R[0]: (
            BotStepText.UPLOAD_R_PATH,
            BotStepText.UPLOAD_R_TARGET,
        ),
        BotCommandText.FORWARD[0]: (
            BotStepText.FORWARD_ORIGIN,
            BotStepText.FORWARD_TARGET,
            BotStepText.FORWARD_START_ID,
            BotStepText.FORWARD_END_ID,
        ),
        BotCommandText.LISTEN_DOWNLOAD[0]: (
            BotStepText.LISTEN_DOWNLOAD_ORIGIN,
        ),
        BotCommandText.LISTEN_FORWARD[0]: (
            BotStepText.LISTEN_FORWARD_ORIGIN,
            BotStepText.LISTEN_FORWARD_TARGET,
        )
    }
    COMMAND_PREFIX_BLACKLIST: tuple = tuple(
        BotCommandText.commands_with_prefix()
    ) + ('/start',)
    LINK_PREVIEW_OPTIONS = LinkPreviewOptions(is_disabled=True)
    MAX_BOT_NOTICE_ITEMS = 20  # 机器人通知条目上限,单次命令链接数超过该值时不再通过机器人通知,避免消息过长编辑频繁触发风控。

    def __init__(self):
        self.user: Union[pyrogram.Client, None] = None
        self.bot: Union[pyrogram.Client, None] = None
        self.is_bot_running: bool = False
        self.bot_task_link: set = set()
        self.gc = GlobalConfig()
        self.root: list = []
        self.auth_filter: Union[pyrogram.filters.Filter, None] = None
        self.last_client: Union[pyrogram.Client, None] = None
        self.last_message: Union[pyrogram.types.Message, None] = None
        self.listen_download_chat: dict = {}
        self.listen_forward_chat: dict = {}
        # 监听的创建者(谁创建就通知谁):链接/规则 -> 创建者用户ID。
        self.listen_download_owner: dict = {}
        self.listen_forward_owner: dict = {}
        # 被监听频道ID -> 创建者用户ID,供监听回调按频道反查归属。
        self.listen_download_chat_owner: dict = {}
        self.handle_media_groups: dict = {}
        self.download_chat_filter: dict = {}
        self.download_chat_active: dict = {}  # 记录正在引导download_chat的用户与其目标频道id的映射,按用户隔离,支持多用户并发。
        self.adding_keywords: dict = {}  # 按用户id隔离的"正在添加的关键词列表",支持多用户并发引导。
        self.command_handlers: dict = {}  # 命令输入模式的handler,按chat_id隔离,支持多用户并发引导。
        self.command_processed: set = set()  # 已通过命令输入模式处理的消息ID,避免与既有handler重复触发。
        self.pending_tasks: dict = {}  # 多步引导的待收集任务状态。
        self.keyword_handlers: dict = {}  # 关键词输入模式的handler,按chat_id隔离。
        self.auth_handlers: dict = {}  # 添加授权用户输入模式的handler,按chat_id隔离。

    @property
    def COMMANDS(self) -> List[BotCommand]:  # noqa.
        """按当前界面语言生成Telegram命令菜单。"""
        command_items = [
            BotCommandText.HELP,
            BotCommandText.DOWNLOAD,
            BotCommandText.TABLE,
            BotCommandText.FORWARD,
            BotCommandText.EXIT,
            BotCommandText.LISTEN_DOWNLOAD,
            BotCommandText.LISTEN_FORWARD,
            BotCommandText.LISTEN_INFO,
            BotCommandText.UPLOAD,
            BotCommandText.UPLOAD_R,
            BotCommandText.DOWNLOAD_CHAT,
            BotCommandText.AUTH
        ]
        commands: List[BotCommand] = []
        for item in command_items:
            commands.append(BotCommand(item[0], _(item[1]).split('\n')[0]))
        return commands

    @staticmethod
    async def authorized_filter(flt, _client, update) -> bool:
        """自定义授权过滤器,实时读取授权用户列表(flt.authorized_ids),支持热更新。"""
        user = getattr(update, 'from_user', None)
        uid = getattr(user, 'id', None)
        return uid is not None and uid in flt.authorized_ids

    @staticmethod
    async def require_root(
            downloader: 'TRMDDownloader',  # noqa.
            query: CallbackQuery
    ) -> bool:
        """非root时编辑当前消息给出提示并返回True,避免二次answer导致提示失效。"""
        if downloader.root and query.from_user.id == downloader.root[0]:
            return False
        try:
            await query.message.edit_text(_('⛔This action is only available to 「root」.'))
        except MessageNotModified:
            pass
        return True

    def _groups_lock(self):
        """返回注册handler用的锁。

        2.2.27起复用dispatcher自带的_groups_lock,与库内add/remove_handler共用
        同一把锁,避免并发写groups时互相覆盖;2.2.26及更早版本没有该属性,
        回退到类属性_fallback_groups_lock(放类属性是为了不破坏pickle/deepcopy)。
        锁内不调用库的add/remove_handler,否则2.2.27的不可重入threading.Lock
        会二次加锁导致死锁。
        """
        lock = getattr(self.bot.dispatcher, '_groups_lock', None)
        return lock if lock is not None else self._fallback_groups_lock

    def add_handler(self, handler, group: int = 0):
        """添加handler到指定的group。

        自行维护groups,不走库的add_handler:2.2.26及更早版本的官方实现用
        create_task异步排队,调用返回时groups尚未变更,且remove不存在的group会抛ValueError。
        [#473](https://github.com/kurigram-org/kurigram/pull/473)在2.2.27
        改为同步+加锁+copy-on-write,但remove仍不静默。这里同步立即生效、不存在时
        静默跳过,也不依赖旧版官方实现所用的client.loop(2.2.27已删除该属性)。
        整体替换groups使handler_worker遍历中的旧字典不受影响,避免触发
        "dictionary changed size during iteration"。

        v1.9.0"设置关键词仅第一次生效"并非异步排队所致:8组对照实测中,add/remove
        用官方异步还是本实现都不影响结果;该问题的主修复是downloader.py在任务
        执行/取消时补的add_keyword_mode_handler(enable=False),用于关闭残留的
        输入模式handler。本写法不依赖库版本、无需运行时判断版本,
        add/remove结果与原自定义实现一致。

        写操作在_groups_lock保护的临界区内完成,防止多线程同时"读-拷贝-替换"
        丢handler。临界区只有字典拷贝与赋值,无await/IO,不会长时间阻塞事件循环。
        """
        dispatcher = self.bot.dispatcher
        with self._groups_lock():
            groups = {g: list(handlers) for g, handlers in dispatcher.groups.items()}
            groups.setdefault(group, []).append(handler)
            dispatcher.groups = groups
        log.info(_('Added handler to group={group}, current handler count: {count}.').format(
            group=group,
            count=len(groups[group])
        ))

    def remove_handler(self, handler, group: int = 0):
        """从指定的group中移除handler。group或handler不存在时静默跳过(与旧实现一致)。

        同样在_groups_lock保护的临界区内以copy-on-write整体替换groups。
        """
        dispatcher = self.bot.dispatcher
        with self._groups_lock():
            groups = {g: list(handlers) for g, handlers in dispatcher.groups.items()}
            if handler not in groups.get(group, []):
                return
            groups[group].remove(handler)
            dispatcher.groups = groups
        log.info(_('Removed handler from group={group}, remaining handler count: {count}.').format(
            group=group,
            count=len(groups[group])
        ))

    def add_keyword_mode_handler(
            self,
            chat_id,
            callback_query: CallbackQuery,
            callback_prompt: Callable,
            enable: bool,
            task_chat_id=None
    ):
        """添加或移除关键词输入模式的handler。

        chat_id为接收文本输入的会话(用户),以它为key保证同一用户同时只有一个输入模式;
        task_chat_id为该输入模式绑定的下载任务(频道),使同一用户的多个任务各写各的配置。
        字典值为(任务频道id, handler),便于切换输入模式时判断上一个归属的任务。
        """
        if task_chat_id is None:
            task_chat_id = chat_id
        if enable:
            # 同一用户若已有输入模式,先清退其旧handler,避免堆积。
            old = self.keyword_handlers.pop(chat_id, None)
            if old:
                self.remove_handler(old[1], group=-1)
            keyword_handler = MessageHandler(
                partial(self.handle_keyword_input, task_chat_id, callback_query, callback_prompt),
                filters=self.auth_filter & pyrogram.filters.chat(chat_id) & pyrogram.filters.text & (  # noqa.
                    lambda client, m: isinstance(
                        m,
                        pyrogram.types.Message
                    ) and m.text and m.text.strip() and not m.text.startswith(
                        '/') and not m.text.startswith('http')
                )
            )
            self.keyword_handlers[chat_id] = (task_chat_id, keyword_handler)
            self.add_handler(keyword_handler, group=-1)
            log.info(_('User input mode enabled, chat_id:"{chat_id}", task_chat_id:"{task_chat_id}".').format(
                chat_id=chat_id,
                task_chat_id=task_chat_id
            ))
        else:
            old = self.keyword_handlers.pop(chat_id, None)
            if old:
                self.remove_handler(old[1], group=-1)
                log.info(_('Input mode closed, handlers cleared.'))

    def add_command_mode_handler(
            self,
            chat_id,
            callback_query: CallbackQuery,
            command: str,
            enable: bool
    ):
        """添加或移除命令输入模式的handler,按chat_id隔离以避免多用户互相串扰。"""
        if enable:
            # 同一用户若已有输入模式,先清退其旧handler,避免堆积。
            old = self.command_handlers.pop(chat_id, None)
            if old:
                self.remove_handler(old, group=-1)
            self.pending_tasks[chat_id] = {'command': command, 'step': 0, 'data': {}}
            command_handler = MessageHandler(
                partial(self.handle_command_input, chat_id, callback_query, command),
                filters=self.auth_filter & pyrogram.filters.chat(chat_id) & pyrogram.filters.text & (  # noqa.
                    lambda client, m: isinstance(
                        m,
                        pyrogram.types.Message
                    ) and m.text and m.text.strip() and not m.text.startswith(self.COMMAND_PREFIX_BLACKLIST)
                )
            )
            self.command_handlers[chat_id] = command_handler
            self.add_handler(command_handler, group=-1)
            log.info(_('Command input mode enabled, chat_id:"{chat_id}", command:"{command}".').format(
                chat_id=chat_id,
                command=command
            ))
        else:
            old = self.command_handlers.pop(chat_id, None)
            if old:
                self.remove_handler(old, group=-1)
                log.info(_('Command input mode closed, handlers cleared.'))
            self.pending_tasks.pop(chat_id, None)

    async def start_command_guide(
            self,
            message: pyrogram.types.Message,
            command: str,
            callback_query: CallbackQuery = None
    ) -> None:
        """启动命令多步引导,与点击蓝色菜单按钮等价。

        用于用户直接发送无参命令(如`/download`)时,替代原有的语法提示文本,
        改为发送首步提示并以ForceReply逐步收集参数,最终组装命令交给既有流程。

        注意:回调场景下message是bot发出的菜单消息,其from_user为bot自身,
        必须用点击者(callback_query.from_user)的id作为chat_id,否则会向bot自身发消息报错。
        """
        chat_id = callback_query.from_user.id if callback_query is not None else message.from_user.id
        steps = Bot.COMMAND_STEPS.get(command)
        if not steps:
            return None
        await self.bot.send_message(
            chat_id=chat_id,
            reply_parameters=ReplyParameters(message_id=message.id),
            text=_(steps[0][1]),
            reply_markup=pyrogram.types.ForceReply(),
            link_preview_options=Bot.LINK_PREVIEW_OPTIONS
        )
        self.add_command_mode_handler(
            chat_id=chat_id,
            callback_query=callback_query,
            command=command,
            enable=True
        )

    async def handle_command_input(
            self,
            chat_id,
            callback_query: CallbackQuery,
            command: str,
            _client: pyrogram.Client,
            message: pyrogram.types.Message
    ) -> None:
        """多步引导:按命令定义的步骤收集用户输入,收集完成后组装命令交给既有流程。"""
        pending = self.pending_tasks.get(chat_id)
        if not pending:
            self.add_command_mode_handler(
                chat_id=chat_id, callback_query=callback_query, command=command, enable=False)
            return None
        # 以pending中记录的最新命令为准进行路由,而非handler绑定时的旧命令参数,防止残留handler误创建任务。
        command = pending['command']
        steps = self.COMMAND_STEPS.get(command, ())
        if not steps:
            self.add_command_mode_handler(
                chat_id=chat_id, callback_query=callback_query, command=command, enable=False)
            return None
        step_idx = pending['step']
        field = steps[step_idx][0]
        text: str = message.text.strip()
        # 按字段类型校验用户输入,不合法则要求重新输入当前步骤。
        if field in (BotStepKeyword.LINK, BotStepKeyword.ORIGIN, BotStepKeyword.TARGET):
            valid_http = text.startswith('http')
            # download_chat的链接字段,forward/listen_forward的源字段,以及forward/listen_forward/upload/upload_r的目标字段,额外支持me/self,指代已登录账号本身(收藏等)。
            valid_me = (text in ('me', 'self') and (
                    (field == BotStepKeyword.LINK and command == BotCommandText.DOWNLOAD_CHAT[0])
                    or (field == BotStepKeyword.ORIGIN and command in (
                BotCommandText.FORWARD[0],
                BotCommandText.LISTEN_FORWARD[0]
            ))
                    or (field == BotStepKeyword.TARGET and command in (
                BotCommandText.FORWARD[0],
                BotCommandText.LISTEN_FORWARD[0],
                BotCommandText.UPLOAD[0],
                BotCommandText.UPLOAD_R[0]
            ))))
            if not (valid_http or valid_me):
                await _client.send_message(
                    chat_id=message.from_user.id,
                    reply_parameters=ReplyParameters(message_id=message.id),
                    text=_('❌Please enter a valid link and send it again.'),
                    link_preview_options=Bot.LINK_PREVIEW_OPTIONS
                )
                return None
        elif field == BotStepKeyword.PATH:
            if not os.path.exists(text):
                await _client.send_message(
                    chat_id=message.from_user.id,
                    reply_parameters=ReplyParameters(message_id=message.id),
                    text=_('❌Please enter a valid path and send it again.'),
                    link_preview_options=Bot.LINK_PREVIEW_OPTIONS
                )
                return None
        elif field in ('start_id', 'end_id'):
            if not text.isdigit():
                await _client.send_message(
                    chat_id=message.from_user.id,
                    reply_parameters=ReplyParameters(message_id=message.id),
                    text=_('❌Please enter a numeric ID and send it again.'),
                    link_preview_options=Bot.LINK_PREVIEW_OPTIONS
                )
                return None
        pending['data'][field] = str(text)
        pending['step'] += 1
        # 还有后续步骤,防group=0的链接/错误handler干扰后,发送下一步提示并继续等待。
        if pending['step'] < len(steps):
            self.command_processed.add(message.id)
            next_hint = _(steps[pending['step']][1])
            await _client.send_message(
                chat_id=message.from_user.id,
                reply_parameters=ReplyParameters(message_id=message.id),
                text=next_hint,
                reply_markup=pyrogram.types.ForceReply(),
                link_preview_options=Bot.LINK_PREVIEW_OPTIONS
            )
            return None
        # 所有步骤收集完成,组装命令交给既有流程,并防group=0重复触发。
        data = pending['data']
        if command == BotCommandText.DOWNLOAD[0]:
            await self.get_download_link_from_bot(client=_client, message=message)
        elif command == BotCommandText.DOWNLOAD_CHAT[0]:
            new_message = copy.copy(message)
            new_message.text = f'/{BotCommandText.DOWNLOAD_CHAT[0]} {data[BotStepKeyword.LINK]}'
            await self.get_download_chat_link_from_bot(client=self.bot, message=new_message)
        elif command in (BotCommandText.UPLOAD[0], BotCommandText.UPLOAD_R[0]):
            cmd = f'/{BotCommandText.UPLOAD[0]}' if command == BotCommandText.UPLOAD[
                0] else f'/{BotCommandText.UPLOAD_R[0]}'
            new_message = copy.copy(message)
            new_message.text = f'{cmd} {data[BotStepKeyword.PATH]} {data[BotStepKeyword.TARGET]}'
            await self.get_upload_link_from_bot(client=self.bot, message=new_message)
        elif command == BotCommandText.FORWARD[0]:
            if not await self.check_download_range(
                    start_id=int(data[BotStepKeyword.START_ID]),
                    end_id=int(data[BotStepKeyword.END_ID]),
                    client=_client,
                    message=message):
                self.command_processed.add(message.id)
                pending['step'] -= 1
                await _client.send_message(
                    chat_id=message.from_user.id,
                    reply_parameters=ReplyParameters(message_id=message.id),
                    text=_(steps[pending['step']][1]),
                    reply_markup=pyrogram.types.ForceReply(),
                    link_preview_options=Bot.LINK_PREVIEW_OPTIONS
                )
                return None
            new_message = copy.copy(message)
            new_message.text = f'/{BotCommandText.FORWARD[0]} {data[BotStepKeyword.ORIGIN]} {data[BotStepKeyword.TARGET]} {data[BotStepKeyword.START_ID]} {data[BotStepKeyword.END_ID]}'
            await self.get_forward_link_from_bot(client=self.bot, message=new_message)
        elif command == BotCommandText.LISTEN_DOWNLOAD[0]:
            new_message = copy.copy(message)
            new_message.text = f'/{BotCommandText.LISTEN_DOWNLOAD[0]} {data[BotStepKeyword.ORIGIN]}'
            await self.on_listen(client=self.bot, message=new_message)
        elif command == BotCommandText.LISTEN_FORWARD[0]:
            new_message = copy.copy(message)
            new_message.text = f'/{BotCommandText.LISTEN_FORWARD[0]} {data[BotStepKeyword.ORIGIN]} {data[BotStepKeyword.TARGET]}'
            await self.on_listen(client=self.bot, message=new_message)
        self.command_processed.add(message.id)
        self.add_command_mode_handler(
            chat_id=chat_id, callback_query=callback_query, command=command, enable=False)
        self.pending_tasks.pop(chat_id, None)

    async def process_error_message(self, client: pyrogram.Client, message: pyrogram.types.Message) -> None:
        if message.from_user.id in self.keyword_handlers:
            return
        if message.from_user.id in self.auth_handlers:
            return
        if message.id in self.command_processed:
            return
        await self.help(client, message)
        await client.send_message(
            chat_id=message.from_user.id,
            reply_parameters=ReplyParameters(message_id=message.id),
            text=_('⚠️Unknown command.\nPlease check the help and retry.'),
            link_preview_options=Bot.LINK_PREVIEW_OPTIONS
        )

    async def handle_keyword_input(
            self,
            chat_id: Union[str, int],
            callback_query: CallbackQuery,
            callback_prompt: Callable,
            _client: pyrogram.Client,
            message: pyrogram.types.Message
    ) -> None:
        """处理用户输入的关键词。chat_id为输入模式绑定的下载任务(频道)id。"""

        text: str = message.text.strip()

        if not text:
            return None
        # 该任务若已执行或取消(配置已移除),则忽略输入,避免写回已失效的配置。
        if chat_id not in self.download_chat_filter:
            return None

        # 以空格分隔关键词。
        keywords = [kw.strip() for kw in text.split() if kw.strip()]
        for keyword in keywords:
            if keyword in self.adding_keywords.get(chat_id, []):
                # 回调数据只携带关键词在列表中的下标,避免超长关键词把callback_data撑破64字节限制。
                keyword_index: int = self.adding_keywords[chat_id].index(keyword)
                try:
                    await callback_query.message.edit_text(
                        rich_message=pyrogram.types.InputRichMessage(
                            blocks=[
                                pyrogram.types.InputRichBlockParagraph(
                                    text=rich_text(
                                        _('🚛`{keyword}` has been added. Choose how to handle it to continue.').format(
                                            keyword=keyword
                                        )
                                    )
                                ),
                                *attach_task([
                                    pyrogram.types.InputRichBlockButtons(buttons=[
                                        pyrogram.types.RichMessageButton(
                                            text=_(BotButton.DROP),
                                            callback_data=f'{BotCallbackText.DROP_KEYWORD}_{keyword_index}'
                                        ),
                                        pyrogram.types.RichMessageButton(
                                            text=_(BotButton.IGNORE),
                                            callback_data=f'{BotCallbackText.IGNORE_KEYWORD}_{keyword_index}'
                                        )
                                    ])
                                ], chat_id)
                            ],
                            skip_entity_detection=True
                        )
                    )
                    return None
                except MessageNotModified:
                    pass
            else:
                self.download_chat_filter[chat_id]['keyword'].keyword[keyword] = True
                self.adding_keywords.setdefault(chat_id, []).append(keyword)  # 添加到正在添加的关键词列表。
                try:
                    await callback_query.message.edit_text(
                        rich_message=pyrogram.types.InputRichMessage(
                            blocks=[
                                pyrogram.types.InputRichBlockParagraph(
                                    text=rich_text(callback_prompt())
                                ),
                                *attach_task(
                                    KeyboardButton.keyword_filter_button(
                                        self.adding_keywords.get(chat_id, []),
                                        match_caption=self.download_chat_filter[chat_id]['keyword'].match_caption,
                                        match_file_name=self.download_chat_filter[chat_id]['keyword'].match_file_name,
                                        case_sensitive=self.download_chat_filter[chat_id]['keyword'].case_sensitive
                                    ),
                                    chat_id
                                )
                            ],
                            skip_entity_detection=True
                        )
                    )
                except MessageNotModified:
                    pass

    @staticmethod
    async def check_download_range(
            start_id: int,
            end_id: int,
            client: pyrogram.Client,
            message: pyrogram.types.Message
    ) -> bool:
        if end_id != -1:
            if start_id > end_id:
                await client.send_message(
                    chat_id=message.from_user.id,
                    reply_parameters=ReplyParameters(message_id=message.id),
                    text=_('❌Start ID > end ID')
                )
                return False
        if start_id == -1 or end_id == -1:
            text: str = _('Unknown error')
            if start_id == -1:
                text: str = _('Start ID not specified')
            if end_id == -1:
                text: str = _('End ID not specified')
            if start_id == end_id:
                text: str = _('Start ID and end ID not specified')
            await client.send_message(
                chat_id=message.from_user.id,
                reply_parameters=ReplyParameters(message_id=message.id),
                text=f'❌{text}'
            )
            return False
        return True

    async def get_download_link_from_bot(
            self,
            client: pyrogram.Client,
            message: pyrogram.types.Message,
            with_upload: Union[dict, None] = None,
            owner: Union[int, None] = None
    ) -> Union[Dict[str, Union[set, pyrogram.types.Message]], None]:
        if message.id in self.command_processed:
            return None
        requester: int = owner if owner is not None else message.from_user.id
        text: str = message.text
        if text == '/download':
            await self.start_command_guide(message=message, command=BotCommandText.DOWNLOAD[0])
            return None
        elif text.startswith('https://t.me/'):
            if text[len('https://t.me/'):].count('/') >= 1:
                text = f'/download {text}'
                return await self.parse_download_command(text, client, message, requester, with_upload)
            else:
                await client.send_message(
                    chat_id=requester,
                    reply_parameters=ReplyParameters(message_id=message.id),
                    text=_('⬇️Use the following command to assign a download task\n`/download https://t.me/x/x`'),
                    link_preview_options=Bot.LINK_PREVIEW_OPTIONS
                )
        elif len(text) <= 25 or text == '/download https://t.me/x/x' or text.endswith('.txt'):
            await self.help(client, message)
            await client.send_message(
                chat_id=requester,
                reply_parameters=ReplyParameters(message_id=message.id),
                text=_('❌Link error.\nPlease check the help and retry.'),
                link_preview_options=Bot.LINK_PREVIEW_OPTIONS
            )
        else:
            return await self.parse_download_command(text, client, message, requester, with_upload)

    async def parse_download_command(
            self,
            text: str,
            client: pyrogram.Client,
            message: pyrogram.types.Message,
            requester: Union[int, None] = None,
            with_upload: Union[dict, None] = None
    ) -> Union[Dict[str, Union[set, pyrogram.types.Message, None]], None]:
        """解析/download命令(含裸链规整后的),返回链接信息。"""
        link: list = text.split()
        link.remove('/download') if '/download' in link else None
        link = [j.rstrip('/') for j in link]
        if (
                safe_index(link, 0, '').startswith('https://t.me/') and
                not safe_index(link, 1, 'https://t.me/').startswith('https://t.me/') and
                len(link) == 3
        ):
            # v1.5.1 支持范围下载。
            start_id: int = int(safe_index(link, 1, -1))
            end_id: int = int(safe_index(link, 2, -1))
            if not await self.check_download_range(
                    start_id=start_id,
                    end_id=end_id,
                    client=client,
                    message=message
            ):
                return None
            right_link: set = set()
            invalid_link: set = set()
            for i in range(start_id, end_id + 1):
                right_link.add(f'{link[0]}/{i}?single')  # v1.6.7 修复范围下载链接为组时,重复下载问题。
        else:
            right_link: set = set([j for j in link if j.startswith('https://t.me/')])
            invalid_link: set = set([j for j in link if not j.startswith('https://t.me/')])
        if right_link:
            if with_upload:
                # 下载后上传场景下,下载环节的通知由后续上传结果统一反馈,这里不再单独发送,避免重复刷屏。
                # 直接静默返回,绝不走到下方的 TOO_MANY_MESSAGE 等通知分支。
                return {
                    'right_link': right_link,
                    'invalid_link': invalid_link,
                    'last_bot_message': None
                }
            # 非下载后上传路径:正常发送下载创建通知(链接过多时改为提示通知已禁用)。
            link_count: int = len(right_link) + len(invalid_link)
            if link_count <= Bot.MAX_BOT_NOTICE_ITEMS:
                notify_text: list = self.update_text(
                    right_link=right_link,
                    invalid_link=invalid_link
                )
            elif invalid_link:
                notify_text: list = [_(BotMessage.TOO_MANY_INVALID_DOWNLOAD_MESSAGE).format(count=len(invalid_link))]
            else:
                notify_text: list = ['\n'.join([_(BotMessage.TASK_ASSIGN), _(BotMessage.TOO_MANY_MESSAGE)])]
            return {
                'right_link': right_link,
                'invalid_link': invalid_link,
                'last_bot_message': await self.safe_process_message(
                    client=client, message=message, requester=requester,
                    text=notify_text
                )
            }
        else:
            return None

    async def get_download_chat_link_from_bot(
            self,
            client: pyrogram.Client,
            message: pyrogram.types.Message
    ):
        text: str = message.text
        if text == '/download_chat':
            await self.start_command_guide(message=message, command=BotCommandText.DOWNLOAD_CHAT[0])
            return None
        command = text.split()
        if len(command) != 2:
            await self.help(client, message)
            await client.send_message(
                chat_id=message.from_user.id,
                reply_parameters=ReplyParameters(message_id=message.id),
                text=_('❌Command syntax error.\nPlease check the help and retry.'),
                link_preview_options=Bot.LINK_PREVIEW_OPTIONS
            )
            return None
        chat_link = command[1]
        try:
            meta = await parse_link(client=self.user, link=chat_link)
        except ValueError:
            meta = None
        if not isinstance(meta, dict):
            await client.send_message(
                chat_id=message.from_user.id,
                reply_parameters=ReplyParameters(message_id=message.id),
                text=_('❌Channel not found'),
                link_preview_options=Bot.LINK_PREVIEW_OPTIONS
            )
            return None
        chat_id = meta.get('chat_id')
        if not chat_id:
            await client.send_message(
                chat_id=message.from_user.id,
                reply_parameters=ReplyParameters(message_id=message.id),
                text=_('❌Unable to get channel name'),
                link_preview_options=Bot.LINK_PREVIEW_OPTIONS
            )
            return None
        if chat_id in self.download_chat_filter:
            await client.send_message(
                chat_id=message.from_user.id,
                reply_parameters=ReplyParameters(message_id=message.id),
                text=_('⚠️This channel is already downloading\n{link}').format(link=chat_link),
                link_preview_options=Bot.LINK_PREVIEW_OPTIONS
            )
            return None
        topic: dict = {}
        while True:
            topic.clear()
            try:
                async for forum_topic in self.user.get_forum_topics(chat_id):
                    topic_name = forum_topic.name or ''
                    topic[f'{forum_topic.id}({topic_name})'] = True
                break
            except (FloodWait, FloodPremiumWait) as e:  # 限流单独处理:走项目既有的限流等待,无限重试而非吞掉。
                amount = e.value
                ConnectionStatus.enter_flood(
                    _('[{user_name}] Too many requests to get topic list, wait {seconds} seconds before continuing.').format(
                        user_name=self.user.name,
                        seconds=amount
                    )
                )
                await asyncio.sleep(amount)
                ConnectionStatus.leave_flood()
                continue
            except (RPCError, AttributeError, ValueError) as e:  # 非话题频道或解析异常按无话题处理,不显示话题按钮。
                topic.clear()
                log.debug(_('"{chat_id}" no topics found, topic buttons not shown due to "{error}"').format(
                    chat_id=chat_id,
                    error=e
                ))
                break
            except Exception as e:
                topic.clear()
                log.info(_('"{chat_id}" no topics found, topic buttons not shown due to "{error}"').format(
                    chat_id=chat_id,
                    error=e
                ))
                break
        log.info(_('"{chat_id}" is a topic channel, showing topic buttons, {count} topics in total.').format(
            chat_id=chat_id,
            count=len(topic)
        )) if topic else None
        self.download_chat_filter[chat_id] = {
            'date_range': DateRangeFilter(),
            'download_type': DownloadTypeFilter(),
            'keyword': KeywordFilter(),
            'comment': False,
            'topic': topic
        }
        self.download_chat_active[message.from_user.id] = chat_id
        log.info(_('"{chat_id}" added to: "{filter}".').format(chat_id=chat_id, filter=self.download_chat_filter))
        format_dtype = ','.join([_(normalize_msgid(str(i))) for i in DownloadType()])
        include_comment = self.download_chat_filter[chat_id]['comment']
        comment: str = _('On') if include_comment else _('Off')
        topic_prompt: str = format_limited_text(
            sorted((topic_key.split('(')[0] for topic_key, status in topic.items() if status), key=int)
            if topic else [], unit=_('topic(s)')
        )
        topic_line: str = _('\n🗂️Included topics: {topic_prompt}').format(
            topic_prompt=topic_prompt
        ) if topic_prompt else ''
        await client.send_rich_message(
            chat_id=message.from_user.id,
            reply_parameters=ReplyParameters(message_id=message.id),
            rich_message=pyrogram.types.InputRichMessage(
                blocks=[
                    pyrogram.types.InputRichBlockParagraph(text=rich_text(_(
                        '💬Download channel:`{chat_id}`\n⏮️Current start date:Earliest\n⏭️Current end date:Latest\n📝Current download types:{format_dtype}\n🔑Current matching keyword:Not set\n👥Include comments:{comment}{topic_line}').format(
                        chat_id=chat_id,
                        format_dtype=format_dtype,
                        comment=comment,
                        topic_line=topic_line
                    )
                    )),
                    *attach_task(
                        KeyboardButton.download_chat_filter_button(include_comment, bool(topic)), chat_id
                    )
                ],
                skip_entity_detection=True
            )
        )

    @staticmethod
    async def safe_process_message(
            client: pyrogram.Client,
            message: pyrogram.types.Message,
            text: list, last_message_id: int = -1,
            button_blocks: Union[list, None] = None,
            requester: Union[int, None] = None,
            entities: Union[list, None] = None
    ) -> pyrogram.types.Message:
        chat_id = requester if requester is not None else message.from_user.id
        if len(text) == 1 and last_message_id != -1:
            if button_blocks:
                blocks = [pyrogram.types.InputRichBlockParagraph(text=rich_text(text[0])), *button_blocks]
                last_bot_message = await client.edit_message_text(
                    chat_id=chat_id,
                    message_id=last_message_id,
                    rich_message=pyrogram.types.InputRichMessage(
                        blocks=blocks,
                        skip_entity_detection=True
                    )
                )
            else:
                last_bot_message = await client.edit_message_text(
                    chat_id=chat_id,
                    message_id=last_message_id,
                    text=text[0],
                    entities=entities,
                    link_preview_options=Bot.LINK_PREVIEW_OPTIONS
                )
            return last_bot_message

        last_bot_messages: list = []
        for t in text:
            last_bot_message: pyrogram.types.Message = await client.send_message(
                chat_id=chat_id,
                reply_parameters=ReplyParameters(message_id=message.id),
                text=t,
                link_preview_options=Bot.LINK_PREVIEW_OPTIONS
            )
            if last_bot_message not in last_bot_messages:
                last_bot_messages.append(last_bot_message)
        return last_bot_messages[-1]

    @staticmethod
    def menu_keyboard(level: str = 'main', is_root: bool = False) -> list:
        """按层级返回富文本按钮块:main为分组主菜单,download/listen/upload/auth为二级子菜单。"""
        config: dict = rc.cached_config()
        if level == 'download':
            button_rows = [
                [
                    pyrogram.types.RichMessageButton(
                        text=_(BotButton.CMD_DOWNLOAD),
                        callback_data=BotCallbackText.COMMAND_DOWNLOAD
                    ),
                    pyrogram.types.RichMessageButton(
                        text=_(BotButton.CMD_DOWNLOAD_CHAT),
                        callback_data=BotCallbackText.COMMAND_DOWNLOAD_CHAT
                    )
                ],
                [
                    pyrogram.types.RichMessageButton(
                        text=_(BotButton.HELP_PAGE),
                        callback_data=BotCallbackText.MENU_BACK
                    )
                ]
            ]
        elif level == 'listen':
            button_rows = [
                [
                    pyrogram.types.RichMessageButton(
                        text=_(BotButton.LISTEN_DOWNLOAD_BTN),
                        callback_data=BotCallbackText.LISTEN_DOWNLOAD_BTN
                    ),
                    pyrogram.types.RichMessageButton(
                        text=_(BotButton.LISTEN_FORWARD_BTN),
                        callback_data=BotCallbackText.LISTEN_FORWARD_BTN
                    )
                ],
                [
                    pyrogram.types.RichMessageButton(
                        text=_(BotButton.LOOKUP_LISTEN_INFO),
                        callback_data=BotCallbackText.LOOKUP_LISTEN_INFO
                    )
                ],
                [
                    pyrogram.types.RichMessageButton(
                        text=_(BotButton.HELP_PAGE),
                        callback_data=BotCallbackText.MENU_BACK
                    )
                ]
            ]
        elif level == 'upload':
            button_rows = [
                [
                    pyrogram.types.RichMessageButton(
                        text=_(BotButton.CMD_UPLOAD),
                        callback_data=BotCallbackText.COMMAND_UPLOAD
                    ),
                    pyrogram.types.RichMessageButton(
                        text=_(BotButton.CMD_UPLOAD_R),
                        callback_data=BotCallbackText.COMMAND_UPLOAD_R
                    )
                ],
                [
                    pyrogram.types.RichMessageButton(
                        text=_(BotButton.HELP_PAGE),
                        callback_data=BotCallbackText.MENU_BACK
                    )
                ]
            ]
        elif level == 'auth':
            button_rows = [
                [
                    pyrogram.types.RichMessageButton(
                        text=_(BotButton.AUTH),
                        callback_data=BotCallbackText.AUTH
                    ),
                    pyrogram.types.RichMessageButton(
                        text=_(BotButton.LOOKUP_AUTH_INFO),
                        callback_data=BotCallbackText.LOOKUP_AUTH_INFO
                    )
                ],
                [
                    pyrogram.types.RichMessageButton(
                        text=_(BotButton.HELP_PAGE),
                        callback_data=BotCallbackText.MENU_BACK
                    )
                ]
            ]
        else:
            feature_rows = [
                [
                    pyrogram.types.RichMessageButton(
                        text=_(BotButton.MENU_DOWNLOAD),
                        callback_data=BotCallbackText.MENU_DOWNLOAD,
                        style=pyrogram.enums.ButtonStyle.PRIMARY
                    ),
                    pyrogram.types.RichMessageButton(
                        text=_(BotButton.MENU_UPLOAD),
                        callback_data=BotCallbackText.MENU_UPLOAD,
                        style=pyrogram.enums.ButtonStyle.PRIMARY
                    )
                ],
                [
                    pyrogram.types.RichMessageButton(
                        text=_(BotButton.CMD_FORWARD),
                        callback_data=BotCallbackText.COMMAND_FORWARD,
                        style=pyrogram.enums.ButtonStyle.PRIMARY
                    ),
                    pyrogram.types.RichMessageButton(
                        text=_(BotButton.MENU_LISTEN),
                        callback_data=BotCallbackText.MENU_LISTEN,
                        style=pyrogram.enums.ButtonStyle.PRIMARY
                    )
                ]
            ]
            auth_row = [
                [
                    pyrogram.types.RichMessageButton(
                        text=_(BotButton.AUTH_MENU),
                        callback_data=BotCallbackText.MENU_AUTH,
                        style=pyrogram.enums.ButtonStyle.PRIMARY
                    )
                ]
            ] if is_root else []
            proxy_seller_url: str = rc.proxy_seller_url
            proxy_seller_row: list = [[
                pyrogram.types.RichMessageButton(
                    text=_(BotButton.PROXY_SELLER),
                    url=proxy_seller_url,
                    style=pyrogram.enums.ButtonStyle.DANGER
                )
            ]] if proxy_seller_url else []
            button_rows = feature_rows + auth_row + [
                [
                    pyrogram.types.RichMessageButton(
                        text=_(BotButton.GITHUB),
                        url=config.get('github', rc.DEFAULT_GITHUB) + '/releases'
                    ),
                    pyrogram.types.RichMessageButton(
                        text=_(BotButton.SUBSCRIBE_CHANNEL),
                        url=config.get('subscribe_channel', rc.DEFAULT_SUBSCRIBE_CHANNEL)
                    )
                ],
                [
                    pyrogram.types.RichMessageButton(
                        text=_(BotButton.VIDEO_TUTORIAL),
                        url=config.get('video_tutorial', rc.DEFAULT_VIDEO_TUTORIAL)
                    ),
                    pyrogram.types.RichMessageButton(
                        text=_(BotButton.PAY),
                        callback_data=BotCallbackText.PAY,
                        style=pyrogram.enums.ButtonStyle.SUCCESS
                    )
                ],
                *proxy_seller_row,
                [
                    pyrogram.types.RichMessageButton(
                        text=_(BotButton.SETTING),
                        callback_data=BotCallbackText.SETTING,
                        style=pyrogram.enums.ButtonStyle.PRIMARY
                    )
                ]
            ]
        return [
            pyrogram.types.InputRichBlockButtons(buttons=row) for row in button_rows
        ]

    async def help(
            self,
            client: Union[pyrogram.Client, None] = None,
            message: Union[pyrogram.types.Message, None] = None,
            user_id: Union[int, None] = None
    ) -> Union[None, dict]:  # client与message都为None时,返回富文本块。
        web = getattr(self, 'web', None)  # 网页面板实例,用于展示认证信息。
        more_feature: bool = False
        if user_id is not None:
            uid = user_id
        elif message and message.from_user:
            uid = message.from_user.id
        else:
            uid = None
        if uid is None or not self.root or uid == self.root[0]:
            more_feature = True
        config: dict = rc.cached_config()
        update_version: str = check_update(  # 远程版本更高时返回该版本号,用于提示可更新。
            remote_version=config.get('version', __version__),
            local_version=__version__
        )
        version: str = f'{VERSION_SEMVER}({update_version}⬆)' if update_version else VERSION_SEMVER
        button_blocks = self.menu_keyboard(
            'main',
            is_root=(uid is None) or (not self.root) or (uid == self.root[0])
        )

        # 按原顺序组装命令列表,授权命令仅对管理员(more_feature)展示。
        command_items = [
            BotCommandText.HELP,
            BotCommandText.DOWNLOAD,
            BotCommandText.TABLE,
            BotCommandText.FORWARD,
            BotCommandText.EXIT,
            BotCommandText.LISTEN_DOWNLOAD,
            BotCommandText.LISTEN_FORWARD,
            BotCommandText.LISTEN_INFO,
            BotCommandText.UPLOAD,
            BotCommandText.UPLOAD_R,
            BotCommandText.DOWNLOAD_CHAT
        ]
        if more_feature:
            command_items.append(BotCommandText.AUTH)
        command_rows = []
        for item in command_items:
            # 按首个\n拆分:前半为说明,后半为语法示例(无\n则语法列为空)。
            _parts = _(item[1]).split('\n', 1)
            _desc = _parts[0]
            _syntax = _parts[1] if len(_parts) > 1 else '–'
            command_rows.append([f'/{item[0]}', _desc, rich_text(_syntax)])

        blocks: List[pyrogram.types.InputRichBlock] = [
            pyrogram.types.InputRichBlockSectionHeading(
                text=f'💎{SOFTWARE_SHORT_NAME}',
                size=1
            ),
            pyrogram.types.InputRichBlockTable(
                cells=[
                    [
                        pyrogram.types.RichBlockTableCell(text=_('Attribute'), is_header=True),
                        pyrogram.types.RichBlockTableCell(text=_('Content'), is_header=True)
                    ],
                    [
                        pyrogram.types.RichBlockTableCell(text=_('Version')),
                        pyrogram.types.RichBlockTableCell(text=pyrogram.types.RichTextCode(version))
                    ],
                    [
                        pyrogram.types.RichBlockTableCell(text=_('Copyright')),
                        pyrogram.types.RichBlockTableCell(text=pyrogram.types.RichTextCode(
                            __copyright__.replace(' <https://github.com/Gentlesprite>', '')
                        ))
                    ],
                    [
                        pyrogram.types.RichBlockTableCell(text=_('License')),
                        pyrogram.types.RichBlockTableCell(text=pyrogram.types.RichTextCode(
                            _('Licensed under the terms of the {license}.').format(license=__license__)
                        ))
                    ]
                ],
                is_bordered=True,
                is_striped=True
            ),
            pyrogram.types.InputRichBlockSectionHeading(
                text=_('🎮️Available commands'),
                size=1
            ),
            pyrogram.types.InputRichBlockTable(
                cells=[
                          [
                              pyrogram.types.RichBlockTableCell(text=_('Command'), is_header=True),
                              pyrogram.types.RichBlockTableCell(text=_('Description'), is_header=True),
                              pyrogram.types.RichBlockTableCell(text=_('Syntax'), is_header=True)
                          ]
                      ] + [
                          [pyrogram.types.RichBlockTableCell(text=cell) for cell in row] for row in command_rows
                      ],
                is_bordered=True,
                is_striped=True
            )
        ]
        if web is not None:
            web_link: str = f'{WebMeta.PROTOCOL}://{web.LOCAL_IP}:{web.port}'
            login_link: str = f'{web_link}/login?token={web.token}'
            blocks.append(pyrogram.types.InputRichBlockSectionHeading(
                text=_('🌐Web configuration'),
                size=1
            ))
            blocks.append(pyrogram.types.InputRichBlockTable(
                cells=[
                    [
                        pyrogram.types.RichBlockTableCell(text=_('Attribute'), is_header=True),
                        pyrogram.types.RichBlockTableCell(text=_('Content'), is_header=True)
                    ],
                    [
                        pyrogram.types.RichBlockTableCell(text=_('Port')),
                        pyrogram.types.RichBlockTableCell(text=str(web.port))
                    ],
                    [
                        pyrogram.types.RichBlockTableCell(text=_('Username')),
                        pyrogram.types.RichBlockTableCell(text=pyrogram.types.RichTextCode(web.username))
                    ],
                    [
                        pyrogram.types.RichBlockTableCell(text=_('Password')),
                        pyrogram.types.RichBlockTableCell(text=pyrogram.types.RichTextCode(web.password))
                    ],
                    [
                        pyrogram.types.RichBlockTableCell(text=_('Link')),
                        pyrogram.types.RichBlockTableCell(text=pyrogram.types.RichTextUrl(text=web_link, url=web_link))
                    ],
                    [
                        pyrogram.types.RichBlockTableCell(text=_('Passwordless login link')),
                        pyrogram.types.RichBlockTableCell(
                            text=pyrogram.types.RichTextUrl(text=login_link, url=login_link))
                    ]
                ],
                is_bordered=True,
                is_striped=True
            ))
            if is_docker():
                blocks.append(pyrogram.types.InputRichBlockSectionHeading(
                    text=_(Issues.DOCKER_HOST_IP_TIP),
                    size=3
                ))
        if more_feature:
            blocks.append(pyrogram.types.InputRichBlockSectionHeading(
                text=_('✨Other features'),
                size=1
            ))
            blocks.append(pyrogram.types.InputRichBlockTable(
                cells=[
                    [
                        pyrogram.types.RichBlockTableCell(text=_('Function'), is_header=True),
                        pyrogram.types.RichBlockTableCell(text=_('Description'), is_header=True)
                    ],
                    [
                        pyrogram.types.RichBlockTableCell(text=_('📨 Forward message')),
                        pyrogram.types.RichBlockTableCell(text=rich_text(_(
                            'Forward messages of type `Video`, `Photo`, `Audio`, `Voice`, `GIF`, `Document`, `Video note`, or `Live photo` to me to create download tasks.')))
                    ]
                ],
                is_bordered=True,
                is_striped=True
            ))
        blocks.extend(button_blocks)
        if not all([client, message]):
            return {'blocks': blocks}
        await client.send_rich_message(
            chat_id=message.from_user.id,
            rich_message=pyrogram.types.InputRichMessage(
                blocks=blocks,
                skip_entity_detection=True
            )
        )

    async def start(
            self,
            client: pyrogram.Client,
            message: pyrogram.types.Message
    ):
        await self.help(client, message)

    @staticmethod
    async def callback_data(client: pyrogram.Client, callback_query: CallbackQuery) -> Union[str, None]:
        try:
            await callback_query.answer()
        except QueryIdInvalid as e:  # 弱网下answer回调可能超过Telegram的query_id有效期(约数秒)而失效。
            log.info(_('Callback answer timed out, query_id expired, skipped this answer due to "{error}"').format(
                error=e
            ))
        data = callback_query.data
        if not data:
            return None
        if isinstance(data, str):
            return data

    @staticmethod
    async def table(
            client: Union[pyrogram.Client, None] = None,
            message: Union[pyrogram.types.Message, None] = None
    ) -> Union[None, dict]:
        button_blocks = [
            pyrogram.types.InputRichBlockButtons(buttons=[
                pyrogram.types.RichMessageButton(
                    _(BotButton.LINK_TABLE),
                    callback_data=BotCallbackText.LINK_TABLE
                ),
                pyrogram.types.RichMessageButton(
                    _(BotButton.COUNT_TABLE),
                    callback_data=BotCallbackText.COUNT_TABLE
                )
            ]),
            pyrogram.types.InputRichBlockButtons(buttons=[
                pyrogram.types.RichMessageButton(
                    _(BotButton.UPLOAD_TABLE),
                    callback_data=BotCallbackText.UPLOAD_TABLE
                )
            ]),
            pyrogram.types.InputRichBlockButtons(buttons=[
                pyrogram.types.RichMessageButton(
                    _(BotButton.HELP_PAGE),
                    callback_data=BotCallbackText.BACK_HELP
                )
            ])
        ]
        text: str = _('📊Output 「statistics table」')
        if not all([client, message]):
            return {
                'button_blocks': button_blocks,
                'text': text
            }
        await client.send_rich_message(
            chat_id=message.from_user.id,
            rich_message=pyrogram.types.InputRichMessage(
                blocks=[
                    pyrogram.types.InputRichBlockSectionHeading(
                        text=rich_text(text),
                        size=2
                    ),
                    *button_blocks
                ],
                skip_entity_detection=True
            )
        )

    async def get_forward_link_from_bot(
            self,
            client: pyrogram.Client,
            message: pyrogram.types.Message
    ) -> Union[Dict[str, Union[list, str]], None]:

        text: str = message.text
        args: list = text.split(maxsplit=5)
        if text == '/forward':
            await self.start_command_guide(message=message, command=BotCommandText.FORWARD[0])
            return None
        try:
            start_id: int = int(safe_index(args, 3, -1))
            end_id: int = int(safe_index(args, 4, -1))
            if not await self.check_download_range(
                    start_id=start_id,
                    end_id=end_id,
                    client=client,
                    message=message):
                return None
        except Exception as e:
            await client.send_message(
                chat_id=message.from_user.id,
                reply_parameters=ReplyParameters(message_id=message.id),
                text=_('❌Command error\n{error}\nUse `/forward https://t.me/A https://t.me/B 1 100`').format(error=e)
            )
            return None
        return {
            'origin_link': args[1],
            'target_link': args[2],
            'message_range': [start_id, end_id]
        }

    async def get_upload_link_from_bot(
            self,
            client: pyrogram.Client,
            message: pyrogram.types.Message,
            delete: bool = False,
            save_directory: str = None,
            recursion: bool = False,
            valid_link_cache: dict = None
    ):
        if not recursion:
            valid_link_cache = {}

        text: str = message.text
        if text == '/upload' or text == '/upload_r':
            command = BotCommandText.UPLOAD[0] if text == '/upload' else BotCommandText.UPLOAD_R[0]
            await self.start_command_guide(message=message, command=command)
            return None

        if text.startswith('/upload '):
            remaining_text = text[len('/upload '):].strip()
            command = '/upload'
        elif text.startswith('/upload_r '):
            remaining_text = text[len('/upload_r '):].strip()
            command = '/upload_r'
        else:
            return None

        parts = remaining_text.rsplit(maxsplit=1)

        if len(parts) == 2:
            file_path = parts[0]  # 文件名部分（可能包含空格）。
            target_link = parts[1]  # URL部分。
            if not recursion:
                if target_link not in valid_link_cache:
                    valid_link_cache[target_link] = await get_valid_chat_id(
                        link=target_link,
                        user_client=self.user,
                        bot_client=self.bot,
                        bot_message=message,
                        error_msg=_('⬇️Target channel does not exist\n{target_link}').format(target_link=target_link)
                    )
                if not valid_link_cache[target_link]:
                    return None
            if os.path.isdir(file_path):
                upload_folder = []
                if command == f'/{BotCommandText.UPLOAD_R[0]}':
                    upload_files = [os.path.join(root, filename) for root, dirs, files in os.walk(file_path) for
                                    filename in files]
                else:
                    upload_files = safe_scan_directory_file(file_path)
                for file_name in upload_files:
                    new_message = copy.copy(message)
                    new_message.text = f'/{BotCommandText.UPLOAD[0]} {os.path.join(file_path, file_name)} {target_link}'
                    upload_folder.append(
                        self.get_upload_link_from_bot(
                            client=client,
                            message=new_message,
                            delete=delete,
                            save_directory=save_directory,
                            recursion=True,
                            valid_link_cache=valid_link_cache
                        )
                    )
                if upload_folder:
                    await client.send_message(
                        chat_id=message.from_user.id,
                        reply_parameters=ReplyParameters(message_id=message.id),
                        text=_('📤Upload task created, please wait\n`{file_path}`').format(file_path=file_path),
                        link_preview_options=Bot.LINK_PREVIEW_OPTIONS
                    )
                    await asyncio.gather(*upload_folder)
                else:
                    await client.send_message(
                        chat_id=message.from_user.id,
                        reply_parameters=ReplyParameters(message_id=message.id),
                        text=_('⚠️Folder is empty\n`{file_path}`').format(file_path=file_path),
                        link_preview_options=Bot.LINK_PREVIEW_OPTIONS
                    )
                return None
            if not os.path.isfile(file_path):
                log.error(_('Upload failed because the file "{file_path}" does not exist.').format(
                    file_path=file_path
                ))
                await client.send_message(
                    chat_id=message.from_user.id,
                    reply_parameters=ReplyParameters(message_id=message.id),
                    text=_('⚠️Upload file does not exist\n`{file_path}`').format(file_path=file_path),
                    link_preview_options=Bot.LINK_PREVIEW_OPTIONS
                )
                return None
            file_size = os.path.getsize(file_path)
            if file_size == 0:
                await client.send_message(
                    chat_id=message.from_user.id,
                    reply_parameters=ReplyParameters(message_id=message.id),
                    text=_('⚠️Upload file size is 0\n`{file_path}`').format(file_path=file_path),
                    link_preview_options=Bot.LINK_PREVIEW_OPTIONS
                )

            if not is_allow_upload(file_size=file_size, is_premium=self.user.me.is_premium):
                format_file_size: str = MetaData.suitable_units_display(file_size, unit='MiB', mebibyte=True)
                await client.send_message(
                    chat_id=message.from_user.id,
                    reply_parameters=ReplyParameters(message_id=message.id),
                    text=_(
                        '⚠️Upload size exceeds the limit ({format_file_size})\n`{file_path}`\n(2000MiB for regular users, 4000MiB for premium users)').format(
                        format_file_size=format_file_size,
                        file_path=file_path
                    ),
                    link_preview_options=Bot.LINK_PREVIEW_OPTIONS
                )
            if not recursion:
                await client.send_message(
                    chat_id=message.from_user.id,
                    reply_parameters=ReplyParameters(message_id=message.id),
                    text=_('📤Upload task created, please wait\n`{file_path}`').format(file_path=file_path),
                    link_preview_options=Bot.LINK_PREVIEW_OPTIONS
                )
            log.info(_('Uploading file: "{file_path}", target channel: "{target_link}".').format(
                file_path=file_path,
                target_link=target_link
            ))
            # 登记上传任务创建者,上传完成或失败的通知在网页面板显示"谁创建的任务"。
            NoticeHub.add_owner(owner=message.from_user.id, user=message.from_user)
            if target_link.startswith('https://t.me/') or target_link in ('me', 'self'):  # 验证目标链接格式。
                return {
                    'target_link': target_link,
                    'valid_link_cache': valid_link_cache,
                    'upload_task': UploadTask(
                        chat_id=None,
                        file_path=file_path,
                        file_id=self.user.rnd_id(),
                        file_size=os.path.getsize(file_path),
                        file_part=[],
                        status=UploadStatus.PENDING,
                        owner=message.from_user.id
                    )
                }
        if not recursion:
            await self.help(client, message)
            await client.send_message(
                chat_id=message.from_user.id,
                reply_parameters=ReplyParameters(message_id=message.id),
                text=_('❌Command error.\nPlease check the help and retry.'),
                link_preview_options=Bot.LINK_PREVIEW_OPTIONS
            )
            return None

    async def exit(
            self,
            client: pyrogram.Client,
            message: pyrogram.types.Message
    ) -> None:
        last_message = await client.send_message(
            chat_id=message.from_user.id,
            text=_('🚧Exit command received.'),
            reply_parameters=ReplyParameters(message_id=message.id),
            link_preview_options=Bot.LINK_PREVIEW_OPTIONS
        )
        self.is_bot_running = False
        await self.safe_edit_message(
            client=client,
            message=message,
            last_message_id=last_message.id,
            text=_('✅Exited successfully.')
        )
        raise SystemExit(0)

    async def on_listen(
            self,
            client: pyrogram.Client,
            message: pyrogram.types.Message
    ) -> Union[Dict[str, list], None]:
        text: str = message.text
        args: list = text.split()
        command: str = args[0]
        links: list = args[1:]
        if text.startswith('/listen_download'):
            if len(args) == 1:
                await self.start_command_guide(message=message, command=BotCommandText.LISTEN_DOWNLOAD[0])
                return None
            last_message: Union[pyrogram.types.Message, str, None] = None
            invalid_links: list = []
            for link in links:
                if not link.startswith('https://t.me/'):
                    invalid_links.append(link)
                    if not last_message:
                        last_message = await client.send_message(
                            chat_id=message.from_user.id,
                            reply_parameters=ReplyParameters(message_id=message.id),
                            text=_(BotMessage.INVALID)
                        )
                    last_message: Union[pyrogram.types.Message, str, None] = await self.safe_edit_message(
                        client=client,
                        message=message,
                        last_message_id=last_message.id,
                        text=safe_message(f'{last_message.text}\n{link}'),
                        entities=last_message.entities
                    )
                for meta in self.listen_forward_chat:
                    listen_link, target_link = meta.split()
                    if listen_link == link:
                        invalid_links.append(listen_link)
                        if not last_message:
                            last_message = await client.send_message(
                                chat_id=message.from_user.id,
                                reply_parameters=ReplyParameters(message_id=message.id),
                                text=_(
                                    '❌The same channel cannot have two listeners at the same time.\n(You have created a listen-and-forward for the following link with `/listen_forward`)')
                            )
                        last_message: Union[pyrogram.types.Message, str, None] = await self.safe_edit_message(
                            client=client,
                            message=message,
                            last_message_id=last_message.id,
                            text=safe_message(f'{last_message.text}\n{listen_link}'),
                            entities=last_message.entities
                        )

            if invalid_links:
                for ivl in invalid_links:
                    if ivl in links:
                        links.remove(ivl)
                if not links:
                    await self.safe_edit_message(
                        client=client,
                        message=message,
                        last_message_id=last_message.id,
                        text=_('❌No valid link found')
                    )
                    return None
            links: list = list(set(links))

        elif text.startswith('/listen_forward'):
            e: str = ''
            len_args: int = len(args)
            if len_args != 3:
                if len_args == 1:
                    await self.start_command_guide(message=message, command=BotCommandText.LISTEN_FORWARD[0])
                    return None
                elif len_args == 2:
                    e: str = _('Command is missing the forward channel')
                await client.send_message(
                    chat_id=message.from_user.id,
                    reply_parameters=ReplyParameters(message_id=message.id),
                    text=_(
                        '❌{error}\n⬇️Syntax below\n`/listen_forward listen_channel forward_channel`\n⬇️Use\n`/listen_forward https://t.me/A https://t.me/B`\n').format(
                        error=e
                    )
                )
                return None
            listen_link: str = args[1]
            target_link: str = args[2]
            if listen_link in self.listen_download_chat:
                await client.send_message(
                    chat_id=message.from_user.id,
                    reply_parameters=ReplyParameters(message_id=message.id),
                    text=_('❌The same channel cannot have two listeners\n'
                           '(You have created a listen download for the following link with '
                           '`/listen_download`)\n{link}').format(link=listen_link)
                )
                return None
            if not listen_link.startswith('https://t.me/') and listen_link not in ('me', 'self'):
                e = _('Invalid listen channel link')
            if not target_link.startswith('https://t.me/') and target_link not in ('me', 'self'):
                e = _('Invalid forward channel link')
            if e != '':
                await client.send_message(
                    chat_id=message.from_user.id,
                    reply_parameters=ReplyParameters(message_id=message.id),
                    text=_(
                        '❌{error}\n⬇️Syntax below\n`/listen_forward listen_channel forward_channel`\n⬇️Use\n`/listen_forward https://t.me/A https://t.me/B`\n').format(
                        error=e
                    )
                )
                return None
        return {'command': command, 'links': links}

    @staticmethod
    async def listen_download(
            client: pyrogram.Client,
            message: pyrogram.types.Message
    ):
        pass

    @staticmethod
    async def listen_forward(
            client: pyrogram.Client,
            message: pyrogram.types.Message
    ):
        pass

    async def cancel_listen(
            self,
            client: pyrogram.Client,
            message: pyrogram.types.Message,
            link: str,
            command: str,
            from_web: bool = False
    ):
        pass

    async def listen_info(
            self,
            client: pyrogram.Client,
            message: pyrogram.types.Message,
            target: Union[int, None] = None,
            edit_message: Union[pyrogram.types.Message, None] = None
    ):
        if not self.listen_forward_chat and not self.listen_download_chat:
            if edit_message is not None:
                try:
                    await edit_message.edit_text(
                        rich_message=pyrogram.types.InputRichMessage(
                            blocks=[
                                pyrogram.types.InputRichBlockSectionHeading(
                                    text=_('🌫️No channels are being monitored.'),
                                    size=3
                                ),
                                *self.menu_keyboard('listen')
                            ],
                            skip_entity_detection=True
                        )
                    )
                except MessageNotModified:
                    pass
            else:
                await client.send_rich_message(
                    chat_id=target if target is not None else message.from_user.id,
                    reply_parameters=ReplyParameters(message_id=message.id),
                    rich_message=pyrogram.types.InputRichMessage(
                        blocks=[
                            pyrogram.types.InputRichBlockSectionHeading(
                                text=_('🌫️No channels are being monitored.'),
                                size=3
                            ),
                            *self.menu_keyboard('listen')
                        ],
                        skip_entity_detection=True
                    )
                )
        else:
            listen_blocks: List[pyrogram.types.InputRichBlock] = []
            if self.listen_download_chat:
                download_cells = [
                                     [pyrogram.types.RichBlockTableCell(
                                         text=_('Channel'),
                                         is_header=True
                                     )]
                                 ] + [
                                     [pyrogram.types.RichBlockTableCell(text=rich_text(link))]
                                     for link in self.listen_download_chat
                                 ]
                listen_blocks.append(pyrogram.types.InputRichBlockSectionHeading(
                    text=rich_text(_('🕵️Listen download')),
                    size=1
                ))
                listen_blocks.append(pyrogram.types.InputRichBlockTable(
                    cells=download_cells,
                    is_bordered=True,
                    is_striped=True
                ))
            if self.listen_forward_chat:
                forward_cells = [
                                    [
                                        pyrogram.types.RichBlockTableCell(text=_('Listening channel'), is_header=True),
                                        pyrogram.types.RichBlockTableCell(text=_('Forwarding channel'), is_header=True)
                                    ]
                                ] + [
                                    [
                                        pyrogram.types.RichBlockTableCell(text=rich_text(link.split()[0])),
                                        pyrogram.types.RichBlockTableCell(text=rich_text(link.split()[1]))
                                    ] if len(link.split()) == 2 else [
                                        pyrogram.types.RichBlockTableCell(text=rich_text(link)),
                                        pyrogram.types.RichBlockTableCell(text='')
                                    ]
                                    for link in self.listen_forward_chat
                                ]
                listen_blocks.append(pyrogram.types.InputRichBlockSectionHeading(
                    text=rich_text(_('📲Listen forward')),
                    size=1
                ))
                listen_blocks.append(pyrogram.types.InputRichBlockTable(
                    cells=forward_cells,
                    is_bordered=True,
                    is_striped=True
                ))
            if edit_message is not None:
                try:
                    await edit_message.edit_text(
                        rich_message=pyrogram.types.InputRichMessage(
                            blocks=[
                                *listen_blocks,
                                *self.menu_keyboard('listen')
                            ],
                            skip_entity_detection=True
                        )
                    )
                except MessageNotModified:
                    pass
            else:
                await client.send_rich_message(
                    chat_id=target if target is not None else message.from_user.id,
                    reply_parameters=ReplyParameters(message_id=message.id),
                    rich_message=pyrogram.types.InputRichMessage(
                        blocks=[
                            *listen_blocks,
                            *self.menu_keyboard('listen')
                        ],
                        skip_entity_detection=True
                    )
                )

    async def auth_user(
            self,
            client: pyrogram.Client,
            message: pyrogram.types.Message
    ) -> None:
        """热添加或热移除授权用户,支持用户ID或@用户名。"""
        # /auth仅root可用:管理员(由root创建)使用直接提示不可用。
        if not self.root or message.from_user.id != self.root[0]:
            await client.send_message(
                chat_id=message.from_user.id,
                reply_parameters=ReplyParameters(message_id=message.id),
                text=_('⛔This command is only available to 「root」.')
            )
            return None
        text: str = message.text
        args: list = text.split()
        if len(args) == 1:
            # 无参数时展示授权管理选项面板(先给按钮,点'查看授权列表'才展示列表)。
            await self.show_auth_menu(client=client, message=message)
            return None
        await self.add_authorized_user(client=client, message=message, target=args[1])

    async def add_authorized_user(
            self,
            client: pyrogram.Client,
            message: pyrogram.types.Message,
            target: str,
            edit_message: Union[pyrogram.types.Message, None] = None
    ) -> None:
        """解析用户ID或@用户名并热添加为授权用户(仅root可调用,此处不校验root)。

        edit_message 非空时(输入模式),结果直接编辑该消息而非另发一条,避免重复提示。
        """
        auth_blocks = self.menu_keyboard('auth')
        # 统一通过 pyrogram 校验用户是否存在,支持用户ID或@用户名。
        target = target.lstrip('@')

        async def _respond(text: str, button_blocks: list = None):
            blocks = [pyrogram.types.InputRichBlockParagraph(text=rich_text(text))]
            if button_blocks:
                blocks.extend(button_blocks)
            rich_message = pyrogram.types.InputRichMessage(
                blocks=blocks,
                skip_entity_detection=True
            )
            if edit_message is not None:
                try:
                    await edit_message.edit_text(rich_message=rich_message)
                except MessageNotModified:
                    pass
            else:
                await client.send_rich_message(
                    chat_id=message.from_user.id,
                    reply_parameters=ReplyParameters(message_id=message.id),
                    rich_message=rich_message
                )

        try:
            uid = (await self.user.get_users(
                int(target) if target.isdigit() else target
            )).id
        except Exception as e:
            await _respond(
                text=_('❌Unable to resolve user "{target}" due to "{error}"').format(
                    target=target,
                    error=e
                ),
                button_blocks=auth_blocks if edit_message is not None else None
            )
            return None
        if uid is None:
            return None
        # root用户本身就拥有全部权限,无需重复授权。
        if self.root and uid == self.root[0]:
            await _respond(
                text=_('👑This user is 「root」 and already has full permissions.'),
                button_blocks=auth_blocks if edit_message is not None else None
            )
            return None
        # 已存在则展示移除按钮,不再重复添加。
        if uid in self.gc.authorized_users:
            await _respond(
                text=_('👥User `{uid}` is already authorized. Remove?').format(uid=uid),
                button_blocks=[pyrogram.types.InputRichBlockButtons(buttons=[
                    pyrogram.types.RichMessageButton(
                        text=_(BotButton.REMOVE_AUTH),
                        callback_data=f'{BotCallbackText.REMOVE_AUTH_USER}_{uid}'
                    ),
                    pyrogram.types.RichMessageButton(
                        text=_(BotButton.LOOKUP_AUTH_INFO),
                        callback_data=BotCallbackText.LOOKUP_AUTH_INFO
                    )
                ])]
            )
            return None
        # 热添加授权用户:实时写入过滤器并持久化到全局配置。
        self.gc.authorized_users.append(uid)
        self.root.append(uid)
        self.gc.config['authorized_users'] = self.gc.authorized_users
        self.gc.save_config(self.gc.config)
        await _respond(
            text=_('✅Added authorized user 「ID」:\n`{uid}`').format(uid=uid),
            button_blocks=auth_blocks
        )
        log.info(_('Added authorized user: "{uid}", current authorized users: "{users}".').format(
            uid=uid,
            users=self.gc.authorized_users
        ))

    def add_auth_mode_handler(
            self,
            chat_id,
            callback_query: CallbackQuery,
            enable: bool
    ):
        """添加或移除"添加授权用户"输入模式的handler,按chat_id隔离以避免多用户互相串扰。"""
        if enable:
            # 同一用户若已有输入模式,先清退其旧handler,避免堆积。
            old = self.auth_handlers.pop(chat_id, None)
            if old:
                self.remove_handler(old, group=-1)
            auth_handler = MessageHandler(
                partial(self.handle_auth_input, chat_id, callback_query),
                filters=self.auth_filter & pyrogram.filters.chat(chat_id) & pyrogram.filters.text & (  # noqa.
                    lambda client, m: isinstance(
                        m,
                        pyrogram.types.Message
                    ) and m.text and m.text.strip() and not m.text.startswith('/')
                )
            )
            self.auth_handlers[chat_id] = auth_handler
            self.add_handler(auth_handler, group=-1)
            log.info(_('Added authorized user input mode enabled, chat_id:"{chat_id}".').format(chat_id=chat_id))
        else:
            old = self.auth_handlers.pop(chat_id, None)
            if old:
                self.remove_handler(old, group=-1)
                log.info(_('Add auth user input mode closed, handlers cleared.'))

    async def handle_auth_input(
            self,
            chat_id,
            callback_query: CallbackQuery,
            _client: pyrogram.Client,
            message: pyrogram.types.Message
    ) -> None:
        """处理root在输入模式下发送的待授权用户ID或@用户名。"""
        # 仅root可授权,且只接收发起者自己的输入。
        if not self.root or message.from_user.id != self.root[0] or message.from_user.id != chat_id:
            self.add_auth_mode_handler(chat_id=chat_id, callback_query=callback_query, enable=False)
            return None
        # 处理结果直接编辑"🔐授权用户管理"这条消息(由 add_authorized_user 完成),避免重复提示。
        await self.add_authorized_user(
            client=self.bot,
            message=message,
            target=message.text.strip(),
            edit_message=callback_query.message
        )
        # 处理完毕关闭输入模式。
        self.add_auth_mode_handler(chat_id=chat_id, callback_query=callback_query, enable=False)

    @staticmethod
    async def show_auth_menu(
            client: pyrogram.Client,
            message: pyrogram.types.Message,
            edit_message: Union[pyrogram.types.Message, None] = None
    ) -> None:
        """/auth 入口选项面板:先给一排按钮,点'查看授权列表'才展示用户列表。"""
        auth_button_blocks = [
            pyrogram.types.InputRichBlockButtons(buttons=[
                pyrogram.types.RichMessageButton(
                    text=_(BotButton.AUTH),
                    callback_data=BotCallbackText.AUTH
                ),
                pyrogram.types.RichMessageButton(
                    text=_(BotButton.VIEW_AUTH_LIST),
                    callback_data=BotCallbackText.VIEW_AUTH_LIST
                )
            ]),
            pyrogram.types.InputRichBlockButtons(buttons=[
                pyrogram.types.RichMessageButton(
                    text=_(BotButton.HELP_PAGE),
                    callback_data=BotCallbackText.MENU_BACK
                )
            ])
        ]
        text = _('🔐「Authorized users」management')
        if edit_message is not None:
            try:
                await edit_message.edit_text(
                    rich_message=pyrogram.types.InputRichMessage(
                        blocks=[
                            pyrogram.types.InputRichBlockSectionHeading(
                                text=rich_text(text),
                                size=2
                            ),
                            *auth_button_blocks
                        ],
                        skip_entity_detection=True
                    )
                )
            except MessageNotModified:
                pass
        else:
            await client.send_rich_message(
                chat_id=message.from_user.id,
                rich_message=pyrogram.types.InputRichMessage(
                    blocks=[
                        pyrogram.types.InputRichBlockSectionHeading(
                            text=rich_text(text),
                            size=2
                        ),
                        *auth_button_blocks
                    ],
                    skip_entity_detection=True
                )
            )

    async def show_authorized_users(
            self,
            client: pyrogram.Client,
            message: pyrogram.types.Message,
            target: Union[int, None] = None,
            edit_message: Union[pyrogram.types.Message, None] = None
    ) -> None:
        """展示当前已授权的额外用户列表。edit_message 非空时(按钮点击)直接编辑该消息。"""
        users = self.gc.authorized_users
        chat_id = target if target is not None else message.from_user.id
        auth_blocks = self.menu_keyboard('auth')

        if not users:
            text = _('🌫️No additional authorized users; only 「root」 can use the bot.')
        else:
            lines = '\n'.join(str(u) for u in users)
            text = _('👥The following 「ID」s are authorized:\n`{lines}`').format(lines=lines)
        heading = pyrogram.types.InputRichBlockSectionHeading(text=rich_text(text), size=3)
        if edit_message is not None:
            try:
                await edit_message.edit_text(
                    rich_message=pyrogram.types.InputRichMessage(
                        blocks=[heading, *auth_blocks],
                        skip_entity_detection=True
                    )
                )
            except MessageNotModified:
                pass
        else:
            await client.send_rich_message(
                chat_id=chat_id,
                reply_parameters=ReplyParameters(message_id=message.id),
                rich_message=pyrogram.types.InputRichMessage(
                    blocks=[heading],
                    skip_entity_detection=True
                )
            )

    async def handle_forwarded_media(
            self,
            user_client: pyrogram.Client,
            user_message: pyrogram.types.Message
    ):
        pass

    async def done_notice(
            self,
            text,
            requester: Union[int, None] = None,
            notice_type: str = NoticeType.DOWNLOAD
    ):
        # 通知不再由机器人发送消息,改为登记到通知中心,由网页面板的「通知」板块展示。
        # 谁创建的任务就归属给谁;未指定requester时回退到最近一条消息(兼容旧行为)。
        # 回退仅作兼容:一旦触发即打warning,避免「静默通知错人」难以察觉。
        owner: Union[int, None] = requester
        if owner is None:
            if self.last_message is not None:
                owner = self.last_message.from_user.id
                # 登记回退创建者的显示名,避免通知只显示数字ID。
                NoticeHub.add_owner(owner=owner, user=self.last_message.from_user)
                log.warning(
                    _('Notification has no creator, falling back to the last message sender.'))
            else:
                log.info(
                    _('Notification has no creator and no recent message; it will be pushed without a creator.'))
        NoticeHub.push(notice_type=notice_type, text=text, owner=owner)
        log.debug(_('Pushed notification, [Type]:"{notice_type}", creator:"{owner}", content:"{text}".').format(
            notice_type=notice_type,
            owner=owner,
            text=text
        ))

    async def start_bot(
            self,
            user_client_obj: pyrogram.Client,
            bot_client_obj: pyrogram.Client
    ) -> str:
        """启动机器人。"""
        try:
            self.bot = bot_client_obj
            self.user = user_client_obj
            root = await self.user.get_me()
            self.root.append(root.id)
            # 将全局配置中的授权用户一并纳入,使其也能操作机器人。
            self.root.extend(
                uid for uid in self.gc.authorized_users
                if isinstance(uid, int) and uid != root.id
            )
            # 基于授权列表(self.root)构建自定义过滤器,实时读取以支持热添加/热移除。
            self.auth_filter = pyrogram.filters.create(
                self.authorized_filter,
                name='AuthorizedUser',
                authorized_ids=self.root
            )
            await bot_client_obj.start()
            await self.bot.set_bot_commands(self.COMMANDS)
            bot = await self.bot.get_me()
            bot_username = getattr(bot, 'username', None)

            self.bot.add_handler(
                MessageHandler(
                    self.start,
                    filters=pyrogram.filters.command(['start']) & self.auth_filter
                )
            )
            self.bot.add_handler(
                MessageHandler(
                    self.help,
                    filters=pyrogram.filters.command([BotCommandText.HELP[0]]) & self.auth_filter
                )
            )
            self.bot.add_handler(
                MessageHandler(
                    self.get_download_link_from_bot,
                    filters=pyrogram.filters.command([BotCommandText.DOWNLOAD[0]]) & self.auth_filter
                )
            )
            self.bot.add_handler(
                MessageHandler(
                    self.get_download_chat_link_from_bot,
                    filters=pyrogram.filters.command([BotCommandText.DOWNLOAD_CHAT[0]]) & self.auth_filter
                )
            )
            self.bot.add_handler(
                MessageHandler(
                    self.get_upload_link_from_bot,
                    filters=pyrogram.filters.command([BotCommandText.UPLOAD[0]]) & self.auth_filter
                )
            )
            self.bot.add_handler(
                MessageHandler(
                    self.get_upload_link_from_bot,
                    filters=pyrogram.filters.command([BotCommandText.UPLOAD_R[0]]) & self.auth_filter
                )
            )
            self.bot.add_handler(
                MessageHandler(
                    self.table,
                    filters=pyrogram.filters.command([BotCommandText.TABLE[0]]) & self.auth_filter
                )
            )
            self.bot.add_handler(
                MessageHandler(
                    self.get_forward_link_from_bot,
                    filters=pyrogram.filters.command([BotCommandText.FORWARD[0]]) & self.auth_filter
                )
            )
            self.bot.add_handler(
                MessageHandler(
                    self.exit,
                    filters=pyrogram.filters.command([BotCommandText.EXIT[0]]) & self.auth_filter
                )
            )
            self.bot.add_handler(
                MessageHandler(
                    self.on_listen,
                    filters=pyrogram.filters.command(
                        [BotCommandText.LISTEN_DOWNLOAD[0], BotCommandText.LISTEN_FORWARD[0]]) & self.auth_filter
                )
            )
            self.bot.add_handler(
                MessageHandler(
                    self.listen_info,
                    filters=pyrogram.filters.command([BotCommandText.LISTEN_INFO[0]]) & self.auth_filter
                )
            )
            self.bot.add_handler(
                MessageHandler(
                    self.auth_user,
                    filters=pyrogram.filters.command([BotCommandText.AUTH[0]]) & self.auth_filter
                )
            )
            self.bot.add_handler(
                MessageHandler(
                    self.get_download_link_from_bot,
                    # 命令输入模式期间,该chat的链接只交给command_handler引导,避免与下载handler重复触发。
                    filters=pyrogram.filters.regex(r'^https://t.me.*') & self.auth_filter & (  # noqa.
                        lambda client, m: m.chat.id not in self.pending_tasks
                    )
                )
            )
            self.user.add_handler(
                MessageHandler(
                    self.handle_forwarded_media,
                    filters=self.auth_filter & pyrogram.filters.forwarded & pyrogram.filters.chat(
                        bot_username) & (
                                    pyrogram.filters.video
                                    | pyrogram.filters.photo
                                    | pyrogram.filters.audio
                                    | pyrogram.filters.voice
                                    | pyrogram.filters.animation
                                    | pyrogram.filters.document
                                    | pyrogram.filters.video_note
                            )
                )
            )
            self.bot.add_handler(
                CallbackQueryHandler(
                    self.callback_data,
                    filters=self.auth_filter
                )
            )
            self.bot.add_handler(
                MessageHandler(
                    self.process_error_message,
                    filters=self.auth_filter & ~(
                            pyrogram.filters.video
                            | pyrogram.filters.photo
                            | pyrogram.filters.audio
                            | pyrogram.filters.voice
                            | pyrogram.filters.animation
                            | pyrogram.filters.document
                            | pyrogram.filters.video_note
                    ) & (  # noqa.
                                lambda client, m: m.chat.id not in self.pending_tasks
                            )
                )
            )
            self.is_bot_running: bool = True
            None if getattr(PARSE_ARGS, 'test', False) and is_production_environment() else await self.send_message_to_bot(text='/start')  # @formatter:off
            return _('🤖「Bot」started successfully ({bot_notice_state}).').format(
                bot_notice_state=_(BotButton.CLOSE_NOTICE) if self.gc.config.get(
                    BotCallbackText.NOTICE) else _(BotButton.OPEN_NOTICE)
            )
        except AccessTokenInvalid as e:
            self.is_bot_running: bool = False
            log.error(_('Bot failed to start, wrong bot_token due to "{error}"').format(
                error=e
            ))
            return _('🤖 「bot」 failed to start, wrong 「bot_token」 due to "{error}"').format(
                error=e
            )
        except Exception as e:
            self.is_bot_running: bool = False
            log.error(_('Bot failed to start due to "{error}"').format(error=e))
            return _('🤖 「bot」 failed to start due to "{error}"').format(error=e)

    async def refresh_bot_commands(self) -> None:
        """按当前界面语言刷新Telegram命令菜单。"""
        if not self.is_bot_running or self.bot is None:
            return
        try:
            await self.bot.set_bot_commands(self.COMMANDS)
        except Exception as e:
            log.warning(_('Failed to refresh bot commands due to "{error}"').format(error=e))

    async def send_message_to_bot(self, text: str, catch: bool = False):
        try:
            bot_username = getattr(await self.bot.get_me(), 'username', None)
            if bot_username:
                return await self.user.send_message(
                    chat_id=bot_username,
                    text=text,
                    link_preview_options=Bot.LINK_PREVIEW_OPTIONS
                )
        except Exception as e:
            if catch:
                raise
            else:
                return e

    @staticmethod
    def update_text(
            right_link: set,
            invalid_link: set
    ) -> list:
        n = '\n'
        right_msg = f'{_(BotMessage.RIGHT)}{n.join(sorted(right_link))}' if right_link else ''
        invalid_msg = _('{invalid}{links}{newline}(see the terminal for details)').format(
            invalid=_(BotMessage.INVALID),
            links=n.join(sorted(invalid_link)),
            newline=n
        ) if invalid_link else ''
        return safe_message(f'{right_msg}{n}{invalid_msg}')

    async def safe_edit_message(
            self, client: pyrogram.Client,
            message: pyrogram.types.Message,
            last_message_id: int,
            text: Union[str, List[str]],
            button_blocks: Union[list, None] = None,
            entities: Union[list, None] = None
    ) -> Union[pyrogram.types.Message, None]:
        while True:
            try:
                if isinstance(text, list):
                    last_message: pyrogram.types.Message = await self.safe_process_message(
                        client=client,
                        message=message,
                        last_message_id=last_message_id,
                        text=text,
                        button_blocks=button_blocks,
                        entities=entities
                    )
                    return last_message
                elif isinstance(text, str):
                    if button_blocks:
                        await client.edit_message_text(
                            chat_id=message.from_user.id,
                            message_id=last_message_id,
                            rich_message=pyrogram.types.InputRichMessage(
                                blocks=[
                                    pyrogram.types.InputRichBlockParagraph(text=rich_text(text)),
                                    *button_blocks
                                ],
                                skip_entity_detection=True
                            )
                        )
                    else:
                        await client.edit_message_text(
                            chat_id=message.from_user.id,
                            message_id=last_message_id,
                            text=text,
                            entities=entities,
                            link_preview_options=Bot.LINK_PREVIEW_OPTIONS
                        )
                    return None
            except MessageNotModified:
                return None
            except (FloodWait, FloodPremiumWait) as e:
                amount = e.value
                ConnectionStatus.enter_flood(
                    _('[{bot_name}] Too many requests to edit the message, wait {seconds} seconds before continuing.').format(
                        bot_name=self.bot.name,
                        seconds=amount
                    )
                )
                await asyncio.sleep(amount)
                ConnectionStatus.leave_flood()
            except Exception:
                raise

    async def send_rich_table(self, message: pyrogram.types.Message, chunks: list) -> None:
        """通过机器人将统计表的Markdown分片逐条发送,规避富文本长度上限。"""
        if self.bot is None or not chunks:
            return None
        chat_id: int = message.chat.id
        for index, chunk in enumerate(chunks, start=1):
            try:
                await self.bot.send_rich_message(
                    chat_id=chat_id,
                    rich_message=pyrogram.types.InputRichMessage(markdown=chunk)
                )
            except Exception as e:
                log.error(_('Failed to send statistics table via bot (part {index}) due to "{error}"').format(
                    index=index,
                    error=e
                ))


class KeyboardButton:
    def __init__(self, callback_query: pyrogram.types.CallbackQuery):
        self.callback_query = callback_query

    async def choice_export_table_button(
            self,
            choice: Union[BotCallbackText, str],
            table_blocks: Union[list, None] = None
    ) -> None:
        """table_blocks非空时表格与按钮同条消息;否则表格已分片发送,单独发按钮消息。"""
        export_callback_data: str = ''
        if choice == BotCallbackText.EXPORT_LINK_TABLE:
            export_callback_data = BotCallbackText.EXPORT_LINK_TABLE
        elif choice == BotCallbackText.EXPORT_COUNT_TABLE:
            export_callback_data = BotCallbackText.EXPORT_COUNT_TABLE
        elif choice == BotCallbackText.EXPORT_UPLOAD_TABLE:
            export_callback_data = BotCallbackText.EXPORT_UPLOAD_TABLE
        buttons = [
            pyrogram.types.InputRichBlockButtons(buttons=[
                pyrogram.types.RichMessageButton(
                    text=_(BotButton.EXPORT_TABLE),
                    callback_data=export_callback_data
                ),
                pyrogram.types.RichMessageButton(
                    text=_(BotButton.RESELECT),
                    callback_data=BotCallbackText.BACK_TABLE
                )
            ]),
            pyrogram.types.InputRichBlockButtons(buttons=[
                pyrogram.types.RichMessageButton(
                    text=_(BotButton.HELP_PAGE),
                    callback_data=BotCallbackText.BACK_HELP
                )
            ])
        ]
        try:
            if table_blocks:
                await self.callback_query.message.edit_text(
                    rich_message=pyrogram.types.InputRichMessage(
                        blocks=[*table_blocks, *buttons],
                        skip_entity_detection=True
                    )
                )
                return None
            message = self.callback_query.message
            await message._client.send_rich_message(  # noqa.
                chat_id=message.chat.id,
                rich_message=pyrogram.types.InputRichMessage(
                    blocks=buttons,
                    skip_entity_detection=True
                )
            )
        except MessageNotModified:
            pass

    async def toggle_setting_button(
            self,
            global_config: dict,
            user_config: dict
    ) -> None:
        try:
            await self.callback_query.message.edit_text(
                rich_message=pyrogram.types.InputRichMessage(
                    blocks=[
                        pyrogram.types.InputRichBlockSectionHeading(
                            text=_(BotButton.SETTING),
                            size=2
                        ),
                        pyrogram.types.InputRichBlockButtons(buttons=[
                            pyrogram.types.RichMessageButton(
                                text=_(BotButton.CLOSE_NOTICE) if global_config.get(
                                    BotCallbackText.NOTICE) else _(BotButton.OPEN_NOTICE),
                                callback_data=BotCallbackText.NOTICE
                            ),
                            pyrogram.types.RichMessageButton(
                                text=_(BotButton.EXPORT_TABLE_SETTING),
                                callback_data=BotCallbackText.EXPORT_TABLE
                            )
                        ]),
                        pyrogram.types.InputRichBlockButtons(buttons=[
                            pyrogram.types.RichMessageButton(
                                text=_(BotButton.CLOSE_EXIT_SHUTDOWN) if user_config.get(
                                    'is_shutdown') else _(BotButton.OPEN_EXIT_SHUTDOWN),
                                callback_data=BotCallbackText.SHUTDOWN
                            ),
                            pyrogram.types.RichMessageButton(
                                text=_(BotButton.FORWARD_SETTING),
                                callback_data=BotCallbackText.FORWARD_SETTING
                            )
                        ]),
                        pyrogram.types.InputRichBlockButtons(buttons=[
                            pyrogram.types.RichMessageButton(
                                text=_(BotButton.DOWNLOAD_SETTING),
                                callback_data=BotCallbackText.DOWNLOAD_SETTING
                            ),
                            pyrogram.types.RichMessageButton(
                                text=_(BotButton.UPLOAD_SETTING),
                                callback_data=BotCallbackText.UPLOAD_SETTING
                            )
                        ]),
                        pyrogram.types.InputRichBlockButtons(buttons=[
                            pyrogram.types.RichMessageButton(
                                text=_(BotButton.HELP_PAGE),
                                callback_data=BotCallbackText.BACK_HELP
                            )
                        ])
                    ],
                    skip_entity_detection=True
                )
            )
        except MessageNotModified:
            pass
        except Exception as e:
            await self.callback_query.message.reply_text(
                _('Failed to switch button state.\n(See the terminal for details)'))
            log.error(_('Failed to switch button state due to "{error}"').format(error=e))

    async def toggle_upload_setting_button(
            self,
            global_config: dict
    ):
        try:
            await self.callback_query.message.edit_text(
                rich_message=pyrogram.types.InputRichMessage(
                    blocks=[
                        pyrogram.types.InputRichBlockSectionHeading(
                            text=_(BotButton.UPLOAD_SETTING),
                            size=2
                        ),
                        pyrogram.types.InputRichBlockButtons(buttons=[
                            pyrogram.types.RichMessageButton(
                                text=_(BotButton.CLOSE_UPLOAD_DOWNLOAD) if global_config.get('upload').get(
                                    'download_upload') else _(BotButton.OPEN_UPLOAD_DOWNLOAD),
                                callback_data=BotCallbackText.UPLOAD_DOWNLOAD
                            ),
                            pyrogram.types.RichMessageButton(
                                text=_(BotButton.CLOSE_UPLOAD_DOWNLOAD_DELETE) if global_config.get('upload').get(
                                    'delete') else _(BotButton.OPEN_UPLOAD_DOWNLOAD_DELETE),
                                callback_data=BotCallbackText.UPLOAD_DOWNLOAD_DELETE
                            )
                        ]),
                        pyrogram.types.InputRichBlockButtons(buttons=[
                            pyrogram.types.RichMessageButton(
                                text=_(BotButton.RETURN),
                                callback_data=BotCallbackText.SETTING
                            )
                        ])
                    ],
                    skip_entity_detection=True
                )
            )
        except MessageNotModified:
            pass

    async def toggle_download_setting_button(
            self,
            user_config: dict
    ):
        try:
            await self.callback_query.message.edit_text(
                rich_message=pyrogram.types.InputRichMessage(
                    blocks=[
                        pyrogram.types.InputRichBlockSectionHeading(
                            text=_(BotButton.DOWNLOAD_SETTING),
                            size=2
                        ),
                        pyrogram.types.InputRichBlockButtons(buttons=[
                            pyrogram.types.RichMessageButton(
                                text=_(BotButton.VIDEO_ON) if DownloadType.VIDEO in user_config.get(
                                    'download_type') else _(BotButton.VIDEO_OFF),
                                callback_data=BotCallbackText.TOGGLE_DOWNLOAD_VIDEO
                            ),
                            pyrogram.types.RichMessageButton(
                                text=_(BotButton.PHOTO_ON) if DownloadType.PHOTO in user_config.get(
                                    'download_type') else _(BotButton.PHOTO_OFF),
                                callback_data=BotCallbackText.TOGGLE_DOWNLOAD_PHOTO
                            )
                        ]),
                        pyrogram.types.InputRichBlockButtons(buttons=[
                            pyrogram.types.RichMessageButton(
                                text=_(BotButton.AUDIO_ON) if DownloadType.AUDIO in user_config.get(
                                    'download_type') else _(BotButton.AUDIO_OFF),
                                callback_data=BotCallbackText.TOGGLE_DOWNLOAD_AUDIO
                            ),
                            pyrogram.types.RichMessageButton(
                                text=_(BotButton.VOICE_ON) if DownloadType.VOICE in user_config.get(
                                    'download_type') else _(BotButton.VOICE_OFF),
                                callback_data=BotCallbackText.TOGGLE_DOWNLOAD_VOICE
                            )
                        ]),
                        pyrogram.types.InputRichBlockButtons(buttons=[
                            pyrogram.types.RichMessageButton(
                                text=_(BotButton.ANIMATION_ON) if DownloadType.ANIMATION in user_config.get(
                                    'download_type') else _(BotButton.ANIMATION_OFF),
                                callback_data=BotCallbackText.TOGGLE_DOWNLOAD_ANIMATION
                            ),
                            pyrogram.types.RichMessageButton(
                                text=_(BotButton.DOCUMENT_ON) if DownloadType.DOCUMENT in user_config.get(
                                    'download_type') else _(BotButton.DOCUMENT_OFF),
                                callback_data=BotCallbackText.TOGGLE_DOWNLOAD_DOCUMENT
                            )
                        ]),
                        pyrogram.types.InputRichBlockButtons(buttons=[
                            pyrogram.types.RichMessageButton(
                                text=_(BotButton.VIDEO_NOTE_ON) if DownloadType.VIDEO_NOTE in user_config.get(
                                    'download_type') else _(BotButton.VIDEO_NOTE_OFF),
                                callback_data=BotCallbackText.TOGGLE_DOWNLOAD_VIDEO_NOTE
                            ),
                            pyrogram.types.RichMessageButton(
                                text=_(BotButton.LIVE_PHOTO_ON) if DownloadType.LIVE_PHOTO in user_config.get(
                                    'download_type') else _(BotButton.LIVE_PHOTO_OFF),
                                callback_data=BotCallbackText.TOGGLE_DOWNLOAD_LIVE_PHOTO
                            )
                        ]),
                        pyrogram.types.InputRichBlockButtons(buttons=[
                            pyrogram.types.RichMessageButton(
                                text=_(BotButton.RETURN),
                                callback_data=BotCallbackText.SETTING
                            )
                        ])
                    ],
                    skip_entity_detection=True
                )
            )
        except MessageNotModified:
            pass

    async def toggle_forward_setting_button(
            self,
            global_config: dict
    ):
        try:
            await self.callback_query.message.edit_text(
                rich_message=pyrogram.types.InputRichMessage(
                    blocks=[
                        pyrogram.types.InputRichBlockSectionHeading(
                            text=_(BotButton.FORWARD_SETTING),
                            size=2
                        ),
                        pyrogram.types.InputRichBlockButtons(buttons=[
                            pyrogram.types.RichMessageButton(
                                text=_(BotButton.VIDEO_ON) if global_config.get('forward_type').get(
                                    'video') else _(BotButton.VIDEO_OFF),
                                callback_data=BotCallbackText.TOGGLE_FORWARD_VIDEO
                            ),
                            pyrogram.types.RichMessageButton(
                                text=_(BotButton.PHOTO_ON) if global_config.get('forward_type').get(
                                    'photo') else _(BotButton.PHOTO_OFF),
                                callback_data=BotCallbackText.TOGGLE_FORWARD_PHOTO
                            )
                        ]),
                        pyrogram.types.InputRichBlockButtons(buttons=[
                            pyrogram.types.RichMessageButton(
                                text=_(BotButton.AUDIO_ON) if global_config.get('forward_type').get(
                                    'audio') else _(BotButton.AUDIO_OFF),
                                callback_data=BotCallbackText.TOGGLE_FORWARD_AUDIO
                            ),
                            pyrogram.types.RichMessageButton(
                                text=_(BotButton.VOICE_ON) if global_config.get('forward_type').get(
                                    'voice') else _(BotButton.VOICE_OFF),
                                callback_data=BotCallbackText.TOGGLE_FORWARD_VOICE
                            )
                        ]),
                        pyrogram.types.InputRichBlockButtons(buttons=[
                            pyrogram.types.RichMessageButton(
                                text=_(BotButton.ANIMATION_ON) if global_config.get('forward_type').get(
                                    'animation') else _(BotButton.ANIMATION_OFF),
                                callback_data=BotCallbackText.TOGGLE_FORWARD_ANIMATION
                            ),
                            pyrogram.types.RichMessageButton(
                                text=_(BotButton.DOCUMENT_ON) if global_config.get('forward_type').get(
                                    'document') else _(BotButton.DOCUMENT_OFF),
                                callback_data=BotCallbackText.TOGGLE_FORWARD_DOCUMENT
                            )
                        ]),
                        pyrogram.types.InputRichBlockButtons(buttons=[
                            pyrogram.types.RichMessageButton(
                                text=_(BotButton.TEXT_ON) if global_config.get('forward_type').get(
                                    'text') else _(BotButton.TEXT_OFF),
                                callback_data=BotCallbackText.TOGGLE_FORWARD_TEXT
                            ),
                            pyrogram.types.RichMessageButton(
                                text=_(BotButton.VIDEO_NOTE_ON) if global_config.get('forward_type').get(
                                    'video_note') else _(BotButton.VIDEO_NOTE_OFF),
                                callback_data=BotCallbackText.TOGGLE_FORWARD_VIDEO_NOTE
                            )
                        ]),
                        pyrogram.types.InputRichBlockButtons(buttons=[
                            pyrogram.types.RichMessageButton(
                                text=_(BotButton.LIVE_PHOTO_ON) if global_config.get('forward_type').get(
                                    'live_photo') else _(BotButton.LIVE_PHOTO_OFF),
                                callback_data=BotCallbackText.TOGGLE_FORWARD_LIVE_PHOTO
                            )
                        ]),
                        pyrogram.types.InputRichBlockButtons(buttons=[
                            pyrogram.types.RichMessageButton(
                                text=_(BotButton.RETURN),
                                callback_data=BotCallbackText.SETTING
                            )
                        ])
                    ],
                    skip_entity_detection=True
                )
            )
        except MessageNotModified:
            pass

    @staticmethod
    def toggle_download_chat_type_filter_button(
            filter_config: dict
    ):
        return [
            pyrogram.types.InputRichBlockButtons(buttons=[
                pyrogram.types.RichMessageButton(
                    text=_(BotButton.VIDEO_ON) if
                    getattr(filter_config['download_type'], DownloadType.VIDEO) else _(BotButton.VIDEO_OFF),
                    callback_data=BotCallbackText.TOGGLE_DOWNLOAD_CHAT_DTYPE_VIDEO
                ),
                pyrogram.types.RichMessageButton(
                    text=_(BotButton.PHOTO_ON) if
                    getattr(filter_config['download_type'], DownloadType.PHOTO) else _(BotButton.PHOTO_OFF),
                    callback_data=BotCallbackText.TOGGLE_DOWNLOAD_CHAT_DTYPE_PHOTO
                )
            ]),
            pyrogram.types.InputRichBlockButtons(buttons=[
                pyrogram.types.RichMessageButton(
                    text=_(BotButton.AUDIO_ON) if
                    getattr(filter_config['download_type'], DownloadType.AUDIO) else _(BotButton.AUDIO_OFF),
                    callback_data=BotCallbackText.TOGGLE_DOWNLOAD_CHAT_DTYPE_AUDIO
                ),
                pyrogram.types.RichMessageButton(
                    text=_(BotButton.VOICE_ON) if
                    getattr(filter_config['download_type'], DownloadType.VOICE) else _(BotButton.VOICE_OFF),
                    callback_data=BotCallbackText.TOGGLE_DOWNLOAD_CHAT_DTYPE_VOICE
                )
            ]),
            pyrogram.types.InputRichBlockButtons(buttons=[
                pyrogram.types.RichMessageButton(
                    text=_(BotButton.ANIMATION_ON) if
                    getattr(filter_config['download_type'], DownloadType.ANIMATION) else _(BotButton.ANIMATION_OFF),
                    callback_data=BotCallbackText.TOGGLE_DOWNLOAD_CHAT_DTYPE_ANIMATION
                ),
                pyrogram.types.RichMessageButton(
                    text=_(BotButton.DOCUMENT_ON) if
                    getattr(filter_config['download_type'], DownloadType.DOCUMENT) else _(BotButton.DOCUMENT_OFF),
                    callback_data=BotCallbackText.TOGGLE_DOWNLOAD_CHAT_DTYPE_DOCUMENT
                )
            ]),
            pyrogram.types.InputRichBlockButtons(buttons=[
                pyrogram.types.RichMessageButton(
                    text=_(BotButton.VIDEO_NOTE_ON) if
                    getattr(filter_config['download_type'], DownloadType.VIDEO_NOTE) else _(BotButton.VIDEO_NOTE_OFF),
                    callback_data=BotCallbackText.TOGGLE_DOWNLOAD_CHAT_DTYPE_VIDEO_NOTE
                ),
                pyrogram.types.RichMessageButton(
                    text=_(BotButton.LIVE_PHOTO_ON) if
                    getattr(filter_config['download_type'], DownloadType.LIVE_PHOTO) else _(BotButton.LIVE_PHOTO_OFF),
                    callback_data=BotCallbackText.TOGGLE_DOWNLOAD_CHAT_DTYPE_LIVE_PHOTO
                )
            ]),
            pyrogram.types.InputRichBlockButtons(buttons=[
                pyrogram.types.RichMessageButton(
                    text=_(BotButton.RETURN),
                    callback_data=BotCallbackText.DOWNLOAD_CHAT_FILTER
                )
            ])
        ]

    async def toggle_table_button(
            self,
            config: dict,
            choice: Union[str, None] = None
    ) -> None:
        try:
            await self.callback_query.message.edit_text(
                rich_message=pyrogram.types.InputRichMessage(
                    blocks=[
                        pyrogram.types.InputRichBlockSectionHeading(
                            text=_(BotButton.EXPORT_TABLE_SETTING),
                            size=2
                        ),
                        pyrogram.types.InputRichBlockButtons(buttons=[
                            pyrogram.types.RichMessageButton(
                                text=_(BotButton.CLOSE_LINK_TABLE) if config.get(
                                    'export_table').get('link') else _(BotButton.OPEN_LINK_TABLE),
                                callback_data=BotCallbackText.TOGGLE_LINK_TABLE
                            ),
                            pyrogram.types.RichMessageButton(
                                text=_(BotButton.CLOSE_COUNT_TABLE) if config.get(
                                    'export_table').get('count') else _(BotButton.OPEN_COUNT_TABLE),
                                callback_data=BotCallbackText.TOGGLE_COUNT_TABLE
                            )
                        ]),
                        pyrogram.types.InputRichBlockButtons(buttons=[
                            pyrogram.types.RichMessageButton(
                                text=_(BotButton.CLOSE_UPLOAD_TABLE) if config.get(
                                    'export_table').get('upload') else _(BotButton.OPEN_UPLOAD_TABLE),
                                callback_data=BotCallbackText.TOGGLE_UPLOAD_TABLE
                            )
                        ]),
                        pyrogram.types.InputRichBlockButtons(buttons=[
                            pyrogram.types.RichMessageButton(
                                text=_(BotButton.RETURN),
                                callback_data=BotCallbackText.SETTING
                            )
                        ])
                    ],
                    skip_entity_detection=True
                )
            )
        except MessageNotModified:
            pass
        except Exception as _e:
            if choice:
                if choice == 'link':
                    prompt: str = _('Link')
                elif choice == 'count':
                    prompt: str = _('Count')
                elif choice == 'upload':
                    prompt: str = _('Upload')
                else:
                    prompt: str = ''
                await self.callback_query.message.reply_text(
                    _('Failed to enable or disable exporting {prompt} statistics table\n(see the terminal for details)').format(
                        prompt=prompt
                    )
                )
                log.error(
                    _('Failed to enable or disable exporting {prompt} statistics table due to "{error}"').format(
                        prompt=prompt,
                        error=_e
                    ))
            else:
                log.error(_('Failed to enable or disable exporting the statistics table due to "{error}"').format(
                    error=_e
                ))

    async def back_table_button(self, text: Union[str, None] = None):
        """重建统计表返回菜单,text为None时沿用当前消息正文。"""
        try:
            paragraph_text = text if text is not None else extract_message_text(self.callback_query.message)
            await self.callback_query.message.edit_text(
                rich_message=pyrogram.types.InputRichMessage(
                    blocks=[
                        pyrogram.types.InputRichBlockParagraph(
                            text=rich_text(paragraph_text)
                        ),
                        pyrogram.types.InputRichBlockButtons(buttons=[
                            pyrogram.types.RichMessageButton(
                                text=_(BotButton.RESELECT),
                                callback_data=BotCallbackText.BACK_TABLE
                            )
                        ]),
                        pyrogram.types.InputRichBlockButtons(buttons=[
                            pyrogram.types.RichMessageButton(
                                text=_(BotButton.HELP_PAGE),
                                callback_data=BotCallbackText.BACK_HELP
                            )
                        ])
                    ],
                    skip_entity_detection=True
                )
            )
        except MessageNotModified:
            pass

    async def task_assign_button(self):
        try:
            await self.callback_query.message.edit_text(
                rich_message=pyrogram.types.InputRichMessage(
                    blocks=[
                        pyrogram.types.InputRichBlockParagraph(
                            text=rich_text(extract_message_text(self.callback_query.message))
                        ),
                        pyrogram.types.InputRichBlockButtons(buttons=[
                            pyrogram.types.RichMessageButton(
                                text=_(BotButton.TASK_ASSIGN),
                                callback_data=BotCallbackText.NULL
                            )
                        ])
                    ],
                    skip_entity_detection=True
                )
            )
        except MessageNotModified:
            pass

    @staticmethod
    def restrict_forward_button():
        return [
            pyrogram.types.InputRichBlockButtons(buttons=[
                pyrogram.types.RichMessageButton(
                    _(BotButton.DOWNLOAD),
                    callback_data=BotCallbackText.DOWNLOAD
                ),
                pyrogram.types.RichMessageButton(
                    _(BotButton.DOWNLOAD_UPLOAD),
                    callback_data=BotCallbackText.DOWNLOAD_UPLOAD
                )
            ])
        ]

    @staticmethod
    def single_button(text: str, callback_data: str):
        return [
            pyrogram.types.InputRichBlockButtons(buttons=[
                pyrogram.types.RichMessageButton(
                    text=text,
                    callback_data=callback_data
                )
            ])
        ]

    @staticmethod
    def download_chat_filter_button(
            include_comment: bool,
            has_topic: bool = False
    ):
        topic_row = [
            pyrogram.types.InputRichBlockButtons(buttons=[
                pyrogram.types.RichMessageButton(
                    text=_(BotButton.TOPIC_SETTING),
                    callback_data=BotCallbackText.DOWNLOAD_CHAT_TOPIC_FILTER
                )
            ])
        ] if has_topic else []
        return [
            pyrogram.types.InputRichBlockButtons(buttons=[
                pyrogram.types.RichMessageButton(
                    text=_(BotButton.DATE_RANGE_SETTING),
                    callback_data=BotCallbackText.DOWNLOAD_CHAT_DATE_FILTER
                ),
                pyrogram.types.RichMessageButton(
                    text=_(BotButton.DOWNLOAD_DTYPE_SETTING),
                    callback_data=BotCallbackText.DOWNLOAD_CHAT_DTYPE_FILTER
                )
            ]),
            pyrogram.types.InputRichBlockButtons(buttons=[
                pyrogram.types.RichMessageButton(
                    text=_(BotButton.KEYWORD_FILTER_SETTING),
                    callback_data=BotCallbackText.DOWNLOAD_CHAT_KEYWORD_FILTER
                ),
                pyrogram.types.RichMessageButton(
                    text=_(BotButton.INCLUDE_COMMENT) if include_comment else _(BotButton.EXCLUDE_COMMENT),
                    callback_data=BotCallbackText.TOGGLE_DOWNLOAD_CHAT_COMMENT
                )
            ]),
            *topic_row,
            pyrogram.types.InputRichBlockButtons(buttons=[
                pyrogram.types.RichMessageButton(
                    text=_(BotButton.EXECUTE_TASK),
                    callback_data=BotCallbackText.DOWNLOAD_CHAT_ID,
                    style=pyrogram.enums.ButtonStyle.SUCCESS
                ),
                pyrogram.types.RichMessageButton(
                    text=_(BotButton.CANCEL_TASK),
                    callback_data=BotCallbackText.DOWNLOAD_CHAT_ID_CANCEL,
                    style=pyrogram.enums.ButtonStyle.DANGER
                )
            ])
        ]

    @staticmethod
    def topic_filter_button(
            topic: dict,
            page: int = 1,
            per_row: int = 2,
            rows_per_page: int = 3
    ):
        """按话题id生成开关按钮,每行per_row个、每页最多rows_per_page排,多页时追加翻页排,默认全部开启。

        返回(键盘, 收敛后的页码, 总页数):页码越界时由本方法统一收敛,调用方直接用返回值存储,
        保证配置里的页码与界面实际渲染的页码一致;总页数供页码选择面板复用,避免另算一套分页常量。
        """
        per_page = per_row * rows_per_page
        # 按话题id数值升序排列,与__filter_prompt提示文案的展示顺序一致;
        # topic来自get_forum_topics的返回顺序,并非按id排序,直接list(topic)会让按钮看起来是乱的。
        topic_keys = sorted(topic, key=lambda _key: int(_key.split('(')[0]))
        total_pages = max(1, (len(topic_keys) + per_page - 1) // per_page)
        # 话题数量在会话内可能被重新探测,页码越界时收敛到合法范围,避免渲染空页。
        page = max(1, min(page, total_pages))
        start = (page - 1) * per_page
        keyboard = []
        page_keys = topic_keys[start:start + per_page]
        for index in range(0, len(page_keys), per_row):
            row = []
            for topic_key in page_keys[index:index + per_row]:
                mark = '✅' if topic[topic_key] else '❌'
                topic_id = topic_key.split('(')[0]
                row.append(
                    pyrogram.types.RichMessageButton(
                        text=f'{mark}{topic_key}',
                        callback_data=f'{BotCallbackPrefix.TOGGLE_TOPIC}{topic_id}'
                    )
                )
            keyboard.append(pyrogram.types.InputRichBlockButtons(buttons=row))
        # 单个批量开关放在话题按钮与翻页排之间,跨页作用于全部话题,减少逐个点击的步骤。
        # 只剩一个开启(即"全部关闭保留1"的结果态)时显示为"全部打开",其余状态为"全部关闭",
        # 点击后在两态间互相切换;话题数<=1时不渲染,避免出现点了无反应的死按钮。
        if len(topic) > 1:
            only_one_enabled: bool = list(topic.values()).count(True) == 1
            keyboard.append(
                pyrogram.types.InputRichBlockButtons(buttons=[
                    pyrogram.types.RichMessageButton(
                        text=_(BotButton.ENABLE_ALL) if only_one_enabled else _(
                            '{disable_all} (but keep the topic with id 1)').format(
                            disable_all=_(BotButton.DISABLE_ALL)
                        ),
                        callback_data=(BotCallbackText.TOPIC_ENABLE_ALL if only_one_enabled
                                       else BotCallbackText.TOPIC_DISABLE_ALL)
                    )
                ])
            )
        if total_pages > 1:
            keyboard.append(
                pyrogram.types.InputRichBlockButtons(buttons=[
                    pyrogram.types.RichMessageButton(
                        text=_(BotButton.TOPIC_PREV_PAGE),
                        # 第一页点上一页循环到最后一页,避免停在原地无反馈。
                        callback_data=f'{BotCallbackPrefix.TOPIC_PAGE}{page - 1 if page > 1 else total_pages}'
                    ),
                    pyrogram.types.RichMessageButton(
                        text=_(BotButton.TOPIC_PAGE_INFO).format(page=page, total=total_pages),
                        callback_data=f'{BotCallbackPrefix.TOPIC_RANGE}1_{total_pages}'
                    ),
                    pyrogram.types.RichMessageButton(
                        text=_(BotButton.TOPIC_NEXT_PAGE),
                        # 最后一页点下一页循环到第一页,避免停在原地无反馈。
                        callback_data=f'{BotCallbackPrefix.TOPIC_PAGE}{page + 1 if page < total_pages else 1}'
                    )
                ])
            )
        keyboard.append(
            pyrogram.types.InputRichBlockButtons(buttons=[
                pyrogram.types.RichMessageButton(
                    text=_(BotButton.RETURN),
                    callback_data=BotCallbackText.DOWNLOAD_CHAT_FILTER
                )
            ])
        )
        return keyboard, page, total_pages

    @staticmethod
    def topic_page_menu_button(
            total_pages: int,
            page: int = 1,
            start: int = 1,
            end: int = 0,
            per_row: int = 4,
            max_buttons: int = 20
    ):
        """生成页码选择面板:区间过宽时递归细分为子区间,区间内页数不多时列成可直达的页码按钮。

        end<=0表示展开到最后一页;区间范围由回调数据携带,不写入任务配置,避免残留状态。
        """
        total_pages = max(1, total_pages)
        # page收敛:None/0/负数回退到1,越界回退到total_pages,与start/end一致防御非法回调。
        page = max(1, min(page or 1, total_pages))
        end = total_pages if end <= 0 else min(end, total_pages)
        start = max(1, min(start, total_pages))
        end = max(start, end)
        span = end - start + 1
        keyboard = []
        if span <= max_buttons:
            for row_start in range(start, end + 1, per_row):
                keyboard.append(pyrogram.types.InputRichBlockButtons(buttons=[
                    pyrogram.types.RichMessageButton(
                        text=str(n),
                        callback_data=f'{BotCallbackPrefix.TOPIC_PAGE}{n}',
                        # 当前所在页用绿色按钮标记,与日期/年份面板的选中态风格一致。
                        style=(pyrogram.enums.ButtonStyle.SUCCESS if n == page
                               else pyrogram.enums.ButtonStyle.DEFAULT)
                    )
                    for n in range(row_start, min(row_start + per_row, end + 1))
                ]))
        else:
            width = max(1, (span + max_buttons - 1) // max_buttons)
            ranges = []
            cursor = start
            while cursor <= end:
                range_end = min(cursor + width - 1, end)
                ranges.append((cursor, range_end))
                cursor = range_end + 1
            for index in range(0, len(ranges), per_row):
                keyboard.append(pyrogram.types.InputRichBlockButtons(buttons=[
                    pyrogram.types.RichMessageButton(
                        text=f'{range_start}~{range_end}',
                        callback_data=f'{BotCallbackPrefix.TOPIC_RANGE}{range_start}_{range_end}',
                        # 当前页落在某区间时,该区间也标记绿色,与页码层选中态呼应,指明下钻路径。
                        style=(pyrogram.enums.ButtonStyle.SUCCESS if range_start <= page <= range_end
                               else pyrogram.enums.ButtonStyle.DEFAULT)
                    )
                    for range_start, range_end in ranges[index:index + per_row]
                ]))
        # 已在顶层时不再显示「返回顶层」:否则点击等于重绘自己,只会抛MessageNotModified,用户看到毫无反应。
        footer = []
        if start > 1 or end < total_pages:
            footer.append(
                pyrogram.types.RichMessageButton(
                    text=_(BotButton.TOPIC_BACK_TO_TOP),
                    callback_data=f'{BotCallbackPrefix.TOPIC_RANGE}1_{total_pages}'
                )
            )
        footer.append(
            pyrogram.types.RichMessageButton(
                text=_(BotButton.RETURN),
                callback_data=BotCallbackText.DOWNLOAD_CHAT_TOPIC_FILTER
            )
        )
        keyboard.append(pyrogram.types.InputRichBlockButtons(buttons=footer))
        return keyboard

    @staticmethod
    def filter_date_range_button():
        return [
            pyrogram.types.InputRichBlockButtons(buttons=[
                pyrogram.types.RichMessageButton(
                    text=_(BotButton.SELECT_START_DATE),
                    callback_data=BotCallbackText.FILTER_START_DATE
                ),
                pyrogram.types.RichMessageButton(
                    text=_(BotButton.SELECT_END_DATE),
                    callback_data=BotCallbackText.FILTER_END_DATE
                )
            ]),
            pyrogram.types.InputRichBlockButtons(buttons=[
                pyrogram.types.RichMessageButton(
                    text=_(BotButton.RETURN),
                    callback_data=BotCallbackText.DOWNLOAD_CHAT_FILTER
                )
            ])
        ]

    async def calendar_keyboard(
            self,
            dtype: Union[CalenderKeyboard, str],
            year: Optional[int] = datetime.datetime.now().year,
            month: Optional[int] = datetime.datetime.now().month,
            selected_date: Optional[str] = None,
            chat_id=None,
            text: Union[str, None] = None
    ):
        """渲染日期选择日历,text为提示正文时与日历合并编辑避免覆盖。"""
        keyboard: list = []
        prev_month: int = month - 1 if month > 1 else 12
        prev_year: int = year if month > 1 else year - 1
        next_month: int = month + 1 if month < 12 else 1
        next_year: int = year if month < 12 else year + 1
        if dtype == CalenderKeyboard.START_TIME_BUTTON:
            _dtype = 'start'
        elif dtype == CalenderKeyboard.END_TIME_BUTTON:
            _dtype = 'end'
        else:
            return None
        nav_row = [
            pyrogram.types.RichMessageButton('◀️', callback_data=f'time_dec_month_{_dtype}_{prev_year}_{prev_month}'),
            # 中间的「年-月」按钮可点击,用于打开年份选择键盘;打开时选中年份即日历当前年。
            pyrogram.types.RichMessageButton(
                f'{year}-{month:02d}',
                callback_data=f'select_year_{_dtype}_{year}_{month}_{year}'
            ),
            pyrogram.types.RichMessageButton('▶️', callback_data=f'time_inc_month_{_dtype}_{next_year}_{next_month}')
        ]
        keyboard.append(pyrogram.types.InputRichBlockButtons(buttons=nav_row))

        week_days = [_('Mon'), _('Tue'), _('Wed'), _('Thu'), _('Fri'), _('Sat'), _('Sun')]
        week_row = [pyrogram.types.RichMessageButton(day, callback_data=BotCallbackText.NULL) for day in week_days]
        keyboard.append(pyrogram.types.InputRichBlockButtons(buttons=week_row))

        cal = calendar.monthcalendar(year, month)
        # 已选日期与当前展示的年月一致时,用绿色按钮标记那一天。
        selected_day: Optional[int] = None
        if selected_date:
            selected_dt = datetime.datetime.strptime(selected_date, '%Y-%m-%d %H:%M:%S')
            if selected_dt.year == year and selected_dt.month == month:
                selected_day = selected_dt.day
        for week in cal:
            row = []
            for day in week:
                if day == 0:
                    row.append(pyrogram.types.RichMessageButton(' ', callback_data=BotCallbackText.NULL))
                else:
                    date_str = f'{year}-{month:02d}-{day:02d} 00:00:00'
                    day_style = pyrogram.enums.ButtonStyle.SUCCESS if day == selected_day else pyrogram.enums.ButtonStyle.DEFAULT
                    row.append(pyrogram.types.RichMessageButton(
                        text=str(day),
                        callback_data=f'set_specific_time_{_dtype}_{date_str}',
                        style=day_style
                    ))
            keyboard.append(pyrogram.types.InputRichBlockButtons(buttons=row))

        keyboard.append(
            pyrogram.types.InputRichBlockButtons(buttons=[
                pyrogram.types.RichMessageButton(
                    text=_(BotButton.CONFIRM_AND_RETURN),
                    callback_data=BotCallbackText.DOWNLOAD_CHAT_DATE_FILTER,
                    style=pyrogram.enums.ButtonStyle.SUCCESS
                ),
                pyrogram.types.RichMessageButton(
                    text=_(BotButton.CANCEL_AND_RETURN),
                    callback_data=f'{BotCallbackText.CANCEL_AND_RETURN}_{_dtype}',
                    style=pyrogram.enums.ButtonStyle.DANGER
                )
            ])
        )
        # 传入chat_id时才挂载任务身份,避免影响其他复用此日历的场合。
        if chat_id is not None:
            keyboard = attach_task(keyboard, chat_id)
        try:
            await self.callback_query.message.edit_text(
                rich_message=pyrogram.types.InputRichMessage(
                    blocks=[
                        pyrogram.types.InputRichBlockParagraph(
                            text=rich_text(
                                text if text is not None
                                else extract_message_text(self.callback_query.message)
                            )
                        ),
                        *keyboard
                    ],
                    skip_entity_detection=True
                )
            )
        except MessageNotModified:
            pass

    async def year_keyboard(
            self,
            dtype: Union[CalenderKeyboard, str],
            year: int,
            month: int,
            selected_year: int,
            chat_id=None
    ):
        # 年份键盘以year为中心展示12个年份(前6年、后5年),◀️▶️按12年整页翻动;
        # selected_year为当前选中的年份,翻页只改变展示窗口,不改变选中年份。
        keyboard: list = []
        start_year: int = year - 6
        end_year: int = start_year + 11
        if dtype == CalenderKeyboard.START_TIME_BUTTON:
            _dtype = 'start'
        elif dtype == CalenderKeyboard.END_TIME_BUTTON:
            _dtype = 'end'
        else:
            return None
        nav_row = [
            pyrogram.types.RichMessageButton(
                '◀️',
                callback_data=f'select_year_{_dtype}_{year - 12}_{month}_{selected_year}'),
            pyrogram.types.RichMessageButton(f'{start_year}~{end_year}', callback_data=BotCallbackText.NULL),
            pyrogram.types.RichMessageButton(
                '▶️',
                callback_data=f'select_year_{_dtype}_{year + 12}_{month}_{selected_year}')
        ]
        keyboard.append(pyrogram.types.InputRichBlockButtons(buttons=nav_row))
        for row_start in range(start_year, end_year + 1, 4):
            row = []
            for _year in range(row_start, row_start + 4):
                # 选中的年份用绿色按钮标记,与其余年份区分。
                year_style = pyrogram.enums.ButtonStyle.SUCCESS if _year == selected_year else pyrogram.enums.ButtonStyle.DEFAULT
                row.append(pyrogram.types.RichMessageButton(
                    text=str(_year),
                    callback_data=f'{BotCallbackPrefix.SELECT_MONTH}{_dtype}_{_year}_{month}',
                    style=year_style
                ))
            keyboard.append(pyrogram.types.InputRichBlockButtons(buttons=row))
        keyboard.append(
            pyrogram.types.InputRichBlockButtons(buttons=[
                pyrogram.types.RichMessageButton(
                    text=_(BotButton.RETURN),
                    # 返回始终回到选中的年份,翻页不会改变它。
                    callback_data=f'set_year_{_dtype}_{selected_year}_{month}'
                ),
                pyrogram.types.RichMessageButton(
                    text=_(BotButton.CANCEL_TASK),
                    callback_data=BotCallbackText.DOWNLOAD_CHAT_ID_CANCEL,
                    style=pyrogram.enums.ButtonStyle.DANGER
                )
            ])
        )
        # 传入chat_id时才挂载任务身份,避免影响其他复用此日历的场合。
        if chat_id is not None:
            keyboard = attach_task(keyboard, chat_id)
        try:
            await self.callback_query.message.edit_text(
                rich_message=pyrogram.types.InputRichMessage(
                    blocks=[
                        pyrogram.types.InputRichBlockParagraph(
                            text=rich_text(extract_message_text(self.callback_query.message))
                        ),
                        *keyboard
                    ],
                    skip_entity_detection=True
                )
            )
        except MessageNotModified:
            pass

    async def month_keyboard(
            self,
            dtype: Union[CalenderKeyboard, str],
            year: int,
            month: int,
            chat_id=None
    ):
        # 月份键盘以4列展示一年12个月,点击月份即回到该年该月的日历。
        keyboard: list = []
        if dtype == CalenderKeyboard.START_TIME_BUTTON:
            _dtype = 'start'
        elif dtype == CalenderKeyboard.END_TIME_BUTTON:
            _dtype = 'end'
        else:
            return None
        # 顶部年份按钮可点击,点击后回到年份选择面板,方便选错年份时重选。
        keyboard.append(pyrogram.types.InputRichBlockButtons(buttons=[
            pyrogram.types.RichMessageButton(
                str(year),
                callback_data=f'{BotCallbackPrefix.SELECT_YEAR}{_dtype}_{year}_{month}_{year}'
            )
        ]))
        for row_start in range(1, 13, 4):
            row = []
            for _month in range(row_start, row_start + 4):
                # 当前月份用绿色按钮标记,与其余月份区分。
                month_style = pyrogram.enums.ButtonStyle.SUCCESS if _month == month else pyrogram.enums.ButtonStyle.DEFAULT
                row.append(pyrogram.types.RichMessageButton(
                    text=f'{_month:02d}',
                    callback_data=f'{BotCallbackPrefix.SET_MONTH}{_dtype}_{year}_{_month}',
                    style=month_style
                ))
            keyboard.append(pyrogram.types.InputRichBlockButtons(buttons=row))
        keyboard.append(
            pyrogram.types.InputRichBlockButtons(buttons=[
                pyrogram.types.RichMessageButton(
                    text=_(BotButton.RETURN),
                    # 返回回到年份选择,并沿用当前选中的年份与月份。
                    callback_data=f'{BotCallbackPrefix.SELECT_YEAR}{_dtype}_{year}_{month}_{year}'
                ),
                pyrogram.types.RichMessageButton(
                    text=_(BotButton.CANCEL_TASK),
                    callback_data=BotCallbackText.DOWNLOAD_CHAT_ID_CANCEL,
                    style=pyrogram.enums.ButtonStyle.DANGER
                )
            ])
        )
        # 传入chat_id时才挂载任务身份,避免影响其他复用此日历的场合。
        if chat_id is not None:
            keyboard = attach_task(keyboard, chat_id)
        try:
            await self.callback_query.message.edit_text(
                rich_message=pyrogram.types.InputRichMessage(
                    blocks=[
                        pyrogram.types.InputRichBlockParagraph(
                            text=rich_text(extract_message_text(self.callback_query.message))
                        ),
                        *keyboard
                    ],
                    skip_entity_detection=True
                )
            )
        except MessageNotModified:
            pass

    @staticmethod
    def time_keyboard(
            dtype: Union[CalenderKeyboard, str],
            date: str,
            adjust_step: Optional[int] = 1
    ):
        dt = datetime.datetime.strptime(date, '%Y-%m-%d %H:%M:%S')
        _dtype = dtype if isinstance(dtype, str) else 'start' if dtype == CalenderKeyboard.START_TIME_BUTTON else 'end'
        hour, minute, second = 'hour', 'minute', 'second'

        def _get_updated_time(field: str, delta: int) -> str:
            new_dt = dt.replace(
                hour=(dt.hour + delta) % 24 if field == hour else dt.hour,
                minute=(dt.minute + delta) % 60 if field == minute else dt.minute,
                second=(dt.second + delta) % 60 if field == second else dt.second
            )
            return new_dt.strftime('%Y-%m-%d %H:%M:%S')

        time_keyboard = [
            pyrogram.types.InputRichBlockButtons(buttons=[
                pyrogram.types.RichMessageButton(
                    text=_('Step value: {adjust_step}').format(adjust_step=adjust_step),
                    callback_data=f'adjust_step_{dtype}_{adjust_step}'
                )
            ]),
            pyrogram.types.InputRichBlockButtons(buttons=[
                pyrogram.types.RichMessageButton(
                    text='◀️',
                    callback_data=f'set_time_{_dtype}_{_get_updated_time(hour, -adjust_step)}'
                ),
                pyrogram.types.RichMessageButton(
                    text=_('Hour'), callback_data=BotCallbackText.NULL
                ),
                pyrogram.types.RichMessageButton(
                    text='▶️',
                    callback_data=f'set_time_{_dtype}_{_get_updated_time(hour, adjust_step)}'
                )
            ]),
            pyrogram.types.InputRichBlockButtons(buttons=[
                pyrogram.types.RichMessageButton(
                    text='◀️',
                    callback_data=f'set_time_{_dtype}_{_get_updated_time(minute, -adjust_step)}'
                ),
                pyrogram.types.RichMessageButton(
                    text=_('Minute'), callback_data=BotCallbackText.NULL
                ),
                pyrogram.types.RichMessageButton(
                    text='▶️',
                    callback_data=f'set_time_{_dtype}_{_get_updated_time(minute, adjust_step)}'
                )
            ]),
            pyrogram.types.InputRichBlockButtons(buttons=[
                pyrogram.types.RichMessageButton(
                    text='◀️',
                    callback_data=f'set_time_{_dtype}_{_get_updated_time(second, -adjust_step)}'
                ),
                pyrogram.types.RichMessageButton(
                    text=_('Second'), callback_data=BotCallbackText.NULL
                ),
                pyrogram.types.RichMessageButton(
                    text='▶️',
                    callback_data=f'set_time_{_dtype}_{_get_updated_time(second, adjust_step)}'
                )
            ]),
            pyrogram.types.InputRichBlockButtons(buttons=[
                pyrogram.types.RichMessageButton(
                    text=_(BotButton.CONFIRM_AND_RETURN),
                    callback_data=BotCallbackText.DOWNLOAD_CHAT_DATE_FILTER,
                    style=pyrogram.enums.ButtonStyle.SUCCESS
                ),
                pyrogram.types.RichMessageButton(
                    text=_(BotButton.CANCEL_AND_RETURN),
                    callback_data=f'{BotCallbackText.CANCEL_AND_RETURN}_{_dtype}',
                    style=pyrogram.enums.ButtonStyle.DANGER
                )
            ])
        ]

        return time_keyboard

    @staticmethod
    def keyword_filter_button(
            adding_keywords: Optional[list] = None,
            match_caption: bool = True,
            match_file_name: bool = False,
            case_sensitive: bool = False
    ):
        """关键词过滤设置按钮。"""
        if adding_keywords:
            keyword_buttons = [
                pyrogram.types.InputRichBlockButtons(buttons=[
                    pyrogram.types.RichMessageButton(
                        text=_(BotButton.INPUT_KEYWORD),
                        callback_data=BotCallbackText.NULL
                    )
                ]),
                pyrogram.types.InputRichBlockButtons(buttons=[
                    pyrogram.types.RichMessageButton(
                        text=_(BotButton.CONFIRM_KEYWORD),
                        callback_data=BotCallbackText.CONFIRM_KEYWORD,
                        style=pyrogram.enums.ButtonStyle.SUCCESS
                    ),
                    pyrogram.types.RichMessageButton(
                        text=_(BotButton.CANCEL),
                        callback_data=BotCallbackText.CANCEL_KEYWORD_INPUT,
                        style=pyrogram.enums.ButtonStyle.DANGER
                    )
                ])
            ]
        else:
            keyword_buttons = [
                pyrogram.types.InputRichBlockButtons(buttons=[
                    pyrogram.types.RichMessageButton(
                        text=_(BotButton.INPUT_KEYWORD),
                        callback_data=BotCallbackText.NULL
                    )
                ]),
                pyrogram.types.InputRichBlockButtons(buttons=[
                    pyrogram.types.RichMessageButton(
                        text=_(BotButton.RETURN),
                        callback_data=BotCallbackText.CANCEL_KEYWORD_INPUT
                    )
                ])
            ]
        keyword_buttons.insert(1, pyrogram.types.InputRichBlockButtons(buttons=[
            pyrogram.types.RichMessageButton(
                text=_(BotButton.MATCH_CAPTION) if match_caption else _(BotButton.NOT_MATCH_CAPTION),
                callback_data=BotCallbackText.TOGGLE_MATCH_CAPTION
            ),
            pyrogram.types.RichMessageButton(
                text=_(BotButton.MATCH_FILE_NAME) if match_file_name else _(BotButton.NOT_MATCH_FILE_NAME),
                callback_data=BotCallbackText.TOGGLE_MATCH_FILE_NAME
            )
        ]))
        keyword_buttons.insert(2, pyrogram.types.InputRichBlockButtons(buttons=[
            pyrogram.types.RichMessageButton(
                text=_(BotButton.CASE_SENSITIVE) if case_sensitive else _(BotButton.NOT_CASE_SENSITIVE),
                callback_data=BotCallbackText.TOGGLE_CASE_SENSITIVE
            )
        ]))
        return keyword_buttons


class CallbackData:
    MAX_ITEMS: int = 100  # 最多保留100条按钮消息的参数,超出后删除最早创建的,避免长时间运行后内存无限增长。

    def __init__(self):
        self.data: dict = {}

    def set(self, message_id: int, meta: dict) -> None:
        """按消息ID存参数,超出上限时删除最早创建的一条。"""
        # 消息ID仅在同一Chat内唯一,多用户私聊撞号会串数据;若需彻底隔离,改用(chat_id,message_id)作key。
        if len(self.data) >= self.MAX_ITEMS:
            first_key = next(iter(self.data))
            self.data.pop(first_key)
        self.data[message_id] = meta


@dataclass
class CallbackContext:
    """回调处理上下文,聚合handler需要访问的对象,避免闭包捕获。"""
    downloader: 'TRMDDownloader'  # noqa.
    client: pyrogram.Client
    query: CallbackQuery
    kb: KeyboardButton
    data: str


class CallbackHandler(ABC):
    """回调处理器基类,子类声明exact/prefixes匹配集合并实handle。"""
    exact: tuple = ()
    prefixes: tuple = ()

    def match(self, data: str) -> bool:
        return data in self.exact or data.startswith(self.prefixes)

    @abstractmethod
    async def handle(self, ctx: CallbackContext) -> None:
        ...


class NoticeHandler(CallbackHandler):
    exact = (BotCallbackText.NOTICE,)

    async def handle(self, ctx: CallbackContext) -> None:
        downloader = ctx.downloader
        query = ctx.query
        kb = ctx.kb
        try:
            downloader.gc.config[BotCallbackText.NOTICE] = not downloader.gc.config.get(BotCallbackText.NOTICE)
            downloader.gc.save_config(downloader.gc.config)
            n_s = _('Enable') if downloader.gc.config.get(BotCallbackText.NOTICE) else _('Disabled')
            n_p = _('Startup notice {n_s}.').format(n_s=n_s)
            log.info(n_p)
            console.log(n_p, style='#FF4689')
            await kb.toggle_setting_button(global_config=downloader.gc.config, user_config=downloader.app.user_config.config)
        except Exception as e:
            await query.message.reply_text(
                _('Failed to enable or disable bot message notifications.\n(See the terminal for details)'))
            log.error(_('Failed to enable or disable bot message notifications due to "{error}"').format(
                error=e
            ))


class PayHandler(CallbackHandler):
    exact = (BotCallbackText.PAY,)

    async def handle(self, ctx: CallbackContext) -> None:
        downloader = ctx.downloader
        client = ctx.client
        query = ctx.query
        await downloader.send_pay_qr(
            client=client,
            chat_id=query.from_user.id
        )
        MetaData.pay()


class BackHandler(CallbackHandler):
    exact = (BotCallbackText.BACK_HELP, BotCallbackText.BACK_TABLE)

    async def handle(self, ctx: CallbackContext) -> None:
        downloader = ctx.downloader
        query = ctx.query
        if ctx.data == BotCallbackText.BACK_HELP:
            meta = await downloader.help()
            try:
                await query.message.edit_text(
                    rich_message=pyrogram.types.InputRichMessage(blocks=meta.get('blocks'))
                )
            except MessageNotModified:
                pass
        elif ctx.data == BotCallbackText.BACK_TABLE:
            meta = await downloader.table()
            try:
                await query.message.edit_text(
                    rich_message=pyrogram.types.InputRichMessage(
                        blocks=[
                            pyrogram.types.InputRichBlockSectionHeading(
                                text=rich_text(meta.get('text', '')),
                                size=2
                            ),
                            *meta.get('button_blocks', [])
                        ],
                        skip_entity_detection=True
                    )
                )
            except MessageNotModified:
                pass


class TaskAssignHandler(CallbackHandler):
    exact = (BotCallbackText.DOWNLOAD, BotCallbackText.DOWNLOAD_UPLOAD)

    async def handle(self, ctx: CallbackContext) -> None:
        downloader = ctx.downloader
        kb = ctx.kb
        query = ctx.query
        meta = downloader.cd.data.pop(ctx.query.message.id, None)
        if not isinstance(meta, dict):
            return None
        origin_link = meta.get('origin_link')
        target_link = meta.get('target_link')
        start_id = meta.get('start_id')
        end_id = meta.get('end_id')
        # 谁点击(创建)任务就反馈给谁:以点击者所在的那条消息作为反馈载体。
        feedback = query.message
        feedback.from_user = query.from_user
        feedback.text = f'/download {origin_link} {start_id} {end_id}'
        if ctx.data == BotCallbackText.DOWNLOAD:
            await downloader.get_download_link_from_bot(client=downloader.last_client, message=feedback)
        elif ctx.data == BotCallbackText.DOWNLOAD_UPLOAD:
            await downloader.get_download_link_from_bot(
                client=downloader.last_client,
                message=feedback,
                with_upload={
                    'link': target_link,
                    'file_name': None,
                    'with_delete': downloader.gc.upload_delete,
                    'send_as_media_group': True,
                    'owner': query.from_user.id
                }
            )
        await kb.task_assign_button()


class ListenInfoHandler(CallbackHandler):
    exact = (BotCallbackText.LOOKUP_LISTEN_INFO,)

    async def handle(self, ctx: CallbackContext) -> None:
        downloader = ctx.downloader
        query = ctx.query
        # 直接编辑当前消息展示监听信息,不再另发一条(也规避向机器人会话发送消息的限制)。
        try:
            await downloader.listen_info(
                client=downloader.bot,
                message=query.message,
                target=query.from_user.id,
                edit_message=query.message
            )
        except Exception as e:
            await query.message.reply_text(_('Failed to view listen info.\n(See the terminal for details)'))
            log.error(_('Failed to send the view-listen-info command due to "{error}"').format(
                error=e
            ))


class LookupAuthInfoHandler(CallbackHandler):
    exact = (BotCallbackText.LOOKUP_AUTH_INFO,)

    async def handle(self, ctx: CallbackContext) -> None:
        downloader = ctx.downloader
        query = ctx.query
        if await Bot.require_root(downloader, query):
            return None
        # 直接编辑当前消息展示授权用户列表,不再另发一条。
        try:
            await downloader.show_authorized_users(
                client=downloader.bot,
                message=query.message,
                target=query.from_user.id,
                edit_message=query.message
            )
        except Exception as e:
            await query.message.reply_text(_('Failed to view authorized users.\n(See the terminal for details)'))
            log.error(_('Failed to send the view-authorized-users command due to "{error}"').format(
                error=e
            ))


class ViewAuthListHandler(CallbackHandler):
    exact = (BotCallbackText.VIEW_AUTH_LIST,)

    async def handle(self, ctx: CallbackContext) -> None:
        downloader = ctx.downloader
        query = ctx.query
        if await Bot.require_root(downloader, query):
            return None
        # 直接编辑当前消息展示授权用户列表,不再另发一条。
        try:
            await downloader.show_authorized_users(
                client=downloader.bot,
                message=query.message,
                target=query.from_user.id,
                edit_message=query.message
            )
        except Exception as e:
            await query.message.reply_text(_('Failed to view authorized users.\n(See the terminal for details)'))
            log.error(_('Failed to send the view-authorized-users command due to "{error}"').format(
                error=e
            ))


class AddAuthHandler(CallbackHandler):
    exact = (BotCallbackText.AUTH,)

    async def handle(self, ctx: CallbackContext) -> None:
        downloader = ctx.downloader
        query = ctx.query
        if await Bot.require_root(downloader, query):
            return None
        # 打开输入模式,提示root发送待授权用户ID或@用户名,并支持取消。
        try:
            await query.message.edit_text(
                rich_message=pyrogram.types.InputRichMessage(
                    blocks=[
                        pyrogram.types.InputRichBlockSectionHeading(
                            text=rich_text(_('➕Enter the 「ID」 or 「@username」 of the user to authorize:')),
                            size=3
                        ),
                        *KeyboardButton.single_button(
                            text=_(BotButton.CANCEL),
                            callback_data=BotCallbackText.CANCEL_AUTH_INPUT
                        )
                    ],
                    skip_entity_detection=True
                )
            )
        except MessageNotModified:
            pass
        downloader.add_auth_mode_handler(
            chat_id=query.from_user.id,
            callback_query=query,
            enable=True
        )


class CancelAuthInputHandler(CallbackHandler):
    exact = (BotCallbackText.CANCEL_AUTH_INPUT,)

    async def handle(self, ctx: CallbackContext) -> None:
        downloader = ctx.downloader
        query = ctx.query
        # 关闭添加授权用户输入模式,无论是否root都安全(无该用户handler时为空操作)。
        downloader.add_auth_mode_handler(
            chat_id=query.from_user.id,
            callback_query=query,
            enable=False
        )
        try:
            await query.message.edit_text(
                rich_message=pyrogram.types.InputRichMessage(
                    blocks=[
                        pyrogram.types.InputRichBlockSectionHeading(
                            text=_('🔐「Authorized users」management'),
                            size=2
                        ),
                        *downloader.menu_keyboard('auth')
                    ],
                    skip_entity_detection=True
                )
            )
        except MessageNotModified:
            pass


class ShutdownHandler(CallbackHandler):
    exact = (BotCallbackText.SHUTDOWN,)

    async def handle(self, ctx: CallbackContext) -> None:
        downloader = ctx.downloader
        query = ctx.query
        kb = ctx.kb
        try:
            downloader.app.user_config.config['is_shutdown'] = not downloader.app.user_config.config.get('is_shutdown')
            downloader.app.user_config.save_config(downloader.app.user_config.config)
            s_s = _('Enable') if downloader.app.user_config.config.get('is_shutdown') else _('Disabled')
            s_p = _('Shut down on exit {s_s}.').format(s_s=s_s)
            log.info(s_p)
            console.log(s_p, style='#FF4689')
            await kb.toggle_setting_button(global_config=downloader.gc.config, user_config=downloader.app.user_config.config)
        except Exception as e:
            await query.message.reply_text(
                _('Failed to enable or disable auto shutdown.\n(See the terminal for details)'))
            log.error(_('Failed to enable or disable auto shutdown due to "{error}"').format(
                error=e
            ))


class SettingsHandler(CallbackHandler):
    exact = (
        BotCallbackText.SETTING,
        BotCallbackText.EXPORT_TABLE,
        BotCallbackText.DOWNLOAD_SETTING,
        BotCallbackText.UPLOAD_SETTING,
        BotCallbackText.FORWARD_SETTING
    )

    async def handle(self, ctx: CallbackContext) -> None:
        downloader = ctx.downloader
        kb = ctx.kb
        if ctx.data == BotCallbackText.SETTING:
            await kb.toggle_setting_button(global_config=downloader.gc.config, user_config=downloader.app.user_config.config)
        elif ctx.data == BotCallbackText.EXPORT_TABLE:
            await kb.toggle_table_button(config=downloader.gc.config)
        elif ctx.data == BotCallbackText.DOWNLOAD_SETTING:
            await kb.toggle_download_setting_button(user_config=downloader.app.user_config.config)
        elif ctx.data == BotCallbackText.UPLOAD_SETTING:
            await kb.toggle_upload_setting_button(global_config=downloader.gc.config)
        elif ctx.data == BotCallbackText.FORWARD_SETTING:
            await kb.toggle_forward_setting_button(global_config=downloader.gc.config)


class TableHandler(CallbackHandler):
    exact = (
        BotCallbackText.LINK_TABLE,
        BotCallbackText.COUNT_TABLE,
        BotCallbackText.UPLOAD_TABLE,
        BotCallbackText.TOGGLE_LINK_TABLE,
        BotCallbackText.TOGGLE_COUNT_TABLE,
        BotCallbackText.TOGGLE_UPLOAD_TABLE,
        BotCallbackText.EXPORT_LINK_TABLE,
        BotCallbackText.EXPORT_COUNT_TABLE,
        BotCallbackText.EXPORT_UPLOAD_TABLE
    )

    async def handle(self, ctx: CallbackContext) -> None:
        downloader = ctx.downloader
        query = ctx.query
        kb = ctx.kb
        data = ctx.data
        if data in (BotCallbackText.LINK_TABLE, BotCallbackText.COUNT_TABLE, BotCallbackText.UPLOAD_TABLE):
            prompt_string = ''
            false_text = ''
            choice = ''
            res = None
            if data == BotCallbackText.LINK_TABLE:
                prompt_string = _('link statistics table')
                false_text = _('🌫️No links to count.')
                choice = BotCallbackText.EXPORT_LINK_TABLE
                res = downloader.app.statistical_table.print_link_table(DownloadTask.TASKS, as_panels=True)
            elif data == BotCallbackText.COUNT_TABLE:
                prompt_string = _('count statistics table')
                false_text = _('🌫️No downloads yet.')
                choice = BotCallbackText.EXPORT_COUNT_TABLE
                res = downloader.app.statistical_table.print_count_table(as_panels=True)
            elif data == BotCallbackText.UPLOAD_TABLE:
                prompt_string = _('upload statistics table')
                false_text = _('🌫️No uploads yet.')
                choice = BotCallbackText.EXPORT_UPLOAD_TABLE
                res = downloader.app.statistical_table.print_upload_table(UploadTask.TASKS, as_panels=True)
            if res:
                table_blocks = [panel.to_rich_table() for panel in res]
                table_chars = sum(
                    len(str(cell.text)) for block in table_blocks
                    for row in block.cells for cell in row
                )
                if table_chars <= 30000:
                    # 未超限:表格块与按钮同一条消息编辑原菜单。
                    await kb.choice_export_table_button(choice=choice, table_blocks=table_blocks)
                else:
                    # 超限:降级为markdown分片发送,按钮单独一条rich消息。
                    if data == BotCallbackText.LINK_TABLE:
                        chunks = downloader.app.statistical_table.print_link_table(DownloadTask.TASKS)
                    elif data == BotCallbackText.COUNT_TABLE:
                        chunks = downloader.app.statistical_table.print_count_table()
                    else:
                        chunks = downloader.app.statistical_table.print_upload_table(UploadTask.TASKS)
                    await downloader.send_rich_table(message=query.message, chunks=chunks)
                    await kb.choice_export_table_button(choice=choice)
                return None
            elif res is False:
                await kb.back_table_button(text=false_text)
                return None
            else:
                await kb.back_table_button(
                    text=_('❌`{prompt_string}` printing failed.\n(see the terminal for details)').format(
                        prompt_string=prompt_string
                    ))
                return None
        elif data in (
                BotCallbackText.TOGGLE_LINK_TABLE,
                BotCallbackText.TOGGLE_COUNT_TABLE,
                BotCallbackText.TOGGLE_UPLOAD_TABLE
        ):
            if data == BotCallbackText.TOGGLE_LINK_TABLE:
                await self.__toggle_export_table(ctx, 'link')
            elif data == BotCallbackText.TOGGLE_COUNT_TABLE:
                await self.__toggle_export_table(ctx, 'count')
            elif data == BotCallbackText.TOGGLE_UPLOAD_TABLE:
                await self.__toggle_export_table(ctx, 'upload')
        elif data in (
                BotCallbackText.EXPORT_LINK_TABLE,
                BotCallbackText.EXPORT_COUNT_TABLE,
                BotCallbackText.EXPORT_UPLOAD_TABLE
        ):
            prompt_string = ''
            folder = ''
            res = False
            if data == BotCallbackText.EXPORT_LINK_TABLE:
                prompt_string = _('link statistics table')
                folder = 'DownloadRecordForm'
                res = downloader.app.statistical_table.print_link_table(link_tasks=DownloadTask.TASKS, export=True, only_export=True)
            elif data == BotCallbackText.EXPORT_COUNT_TABLE:
                prompt_string = _('count statistics table')
                folder = 'DownloadRecordForm'
                res = downloader.app.statistical_table.print_count_table(export=True, only_export=True)
            elif data == BotCallbackText.EXPORT_UPLOAD_TABLE:
                prompt_string = _('upload statistics table')
                folder = 'UploadRecordForm'
                res = downloader.app.statistical_table.print_upload_table(upload_tasks=UploadTask.TASKS, export=True, only_export=True)
            if res:
                folder = 'form' if is_docker() else folder
                await kb.back_table_button(text=_(
                    '✅`{prompt_string}` has been sent to your 「terminal」 and 「exported」 as a table.\n(Check the `{folder}` folder in the software directory)').format(
                    prompt_string=prompt_string,
                    folder=folder
                ))
                return None
            elif res is False:
                await kb.back_table_button(text=_('🌫️No links to count.'))
                return None
            else:
                await kb.back_table_button(
                    text=_('❌`{prompt_string}` export failed.\n(see the terminal for details)').format(
                        prompt_string=prompt_string
                    ))
                return None

    @staticmethod
    async def __toggle_export_table(ctx: CallbackContext, table_type: str) -> None:
        downloader = ctx.downloader
        kb = ctx.kb
        export_config = downloader.gc.config.get('export_table')
        export_config[table_type] = not export_config.get(table_type)
        if table_type == 'link':
            t_t = _('link statistics table')
        elif table_type == 'count':
            t_t = _('count statistics table')
        elif table_type == 'upload':
            t_t = _('upload statistics table')
        else:
            t_t = _('statistics table')
        s_t = _('Enable') if export_config.get(table_type) else _('Disabled')
        t_p = _('Export {t_t} on exit {s_t}.').format(t_t=t_t, s_t=s_t)
        console.log(t_p, style='#FF4689')
        log.info(t_p)
        downloader.gc.save_config(downloader.gc.config)
        await kb.toggle_table_button(config=downloader.gc.config, choice=table_type)


class UploadDownloadSettingHandler(CallbackHandler):
    exact = (BotCallbackText.UPLOAD_DOWNLOAD, BotCallbackText.UPLOAD_DOWNLOAD_DELETE)

    async def handle(self, ctx: CallbackContext) -> None:
        downloader = ctx.downloader
        query = ctx.query
        kb = ctx.kb
        try:
            if ctx.data == BotCallbackText.UPLOAD_DOWNLOAD:
                self.__toggle_upload_param(downloader, 'download_upload')
            elif ctx.data == BotCallbackText.UPLOAD_DOWNLOAD_DELETE:
                self.__toggle_upload_param(downloader, 'delete')
            downloader.gc.save_config(downloader.gc.config)
            await kb.toggle_upload_setting_button(global_config=downloader.gc.config)
        except Exception as e:
            await query.message.reply_text(_('Upload settings failed.\n(See the terminal for details)'))
            log.error(_('Upload settings failed due to "{error}"').format(error=e))

    @staticmethod
    def __toggle_upload_param(downloader, param):
        current = downloader.gc.get_nesting_config(
            default_nesting=downloader.gc.default_upload_nesting, param='upload', nesting_param=param)
        downloader.gc.config.get('upload', downloader.gc.default_upload_nesting)[param] = not current
        u_s = _('Disable') if current else _('Enabled')
        u_p = ''
        if param == 'delete':
            u_p = _(
                'For "restricted forwarding", uploading after download and "deleting uploaded local files" is {u_s}.').format(
                u_s=u_s
            )
        elif param == 'download_upload':
            u_p = _('For "restricted forwarding", upload after download is {u_s}.').format(u_s=u_s)
        console.log(u_p, style='#FF4689')
        log.info(u_p)


class DownloadTypeHandler(CallbackHandler):
    exact = (
        BotCallbackText.TOGGLE_DOWNLOAD_VIDEO,
        BotCallbackText.TOGGLE_DOWNLOAD_PHOTO,
        BotCallbackText.TOGGLE_DOWNLOAD_AUDIO,
        BotCallbackText.TOGGLE_DOWNLOAD_VOICE,
        BotCallbackText.TOGGLE_DOWNLOAD_ANIMATION,
        BotCallbackText.TOGGLE_DOWNLOAD_DOCUMENT,
        BotCallbackText.TOGGLE_DOWNLOAD_VIDEO_NOTE,
        BotCallbackText.TOGGLE_DOWNLOAD_LIVE_PHOTO
    )

    async def handle(self, ctx: CallbackContext) -> None:
        downloader = ctx.downloader
        query = ctx.query
        kb = ctx.kb
        try:
            if ctx.data == BotCallbackText.TOGGLE_DOWNLOAD_VIDEO:
                self.__toggle_download_type(downloader, 'video')
            elif ctx.data == BotCallbackText.TOGGLE_DOWNLOAD_PHOTO:
                self.__toggle_download_type(downloader, 'photo')
            elif ctx.data == BotCallbackText.TOGGLE_DOWNLOAD_AUDIO:
                self.__toggle_download_type(downloader, 'audio')
            elif ctx.data == BotCallbackText.TOGGLE_DOWNLOAD_VOICE:
                self.__toggle_download_type(downloader, 'voice')
            elif ctx.data == BotCallbackText.TOGGLE_DOWNLOAD_ANIMATION:
                self.__toggle_download_type(downloader, 'animation')
            elif ctx.data == BotCallbackText.TOGGLE_DOWNLOAD_DOCUMENT:
                self.__toggle_download_type(downloader, 'document')
            elif ctx.data == BotCallbackText.TOGGLE_DOWNLOAD_VIDEO_NOTE:
                self.__toggle_download_type(downloader, 'video_note')
            elif ctx.data == BotCallbackText.TOGGLE_DOWNLOAD_LIVE_PHOTO:
                self.__toggle_download_type(downloader, 'live_photo')
            downloader.app.user_config.config['download_type'] = downloader.app.user_config.download_type
            downloader.app.user_config.save_config(downloader.app.user_config.config)
            await kb.toggle_download_setting_button(downloader.app.user_config.config)
        except ValueError:
            await query.message.reply_text(_('⚠️Select at least one download type'))
        except Exception as e:
            await query.message.reply_text(_('Download type settings failed.\n(See the terminal for details)'))
            log.error(_('Download type settings failed due to "{error}"').format(error=e))

    @staticmethod
    def __toggle_download_type(downloader, param):
        if param in downloader.app.user_config.download_type:
            if len(downloader.app.user_config.download_type) == 1:
                raise ValueError
            f_s = _('Disable')
            downloader.app.user_config.download_type.remove(param)
        else:
            f_s = _('Enable')
            downloader.app.user_config.download_type.append(param)
        f_p = _('Download for "{f_s}" {param}.').format(f_s=f_s, param=param)
        console.log(f_p, style='#FF4689')
        log.info(f_p)


class ForwardTypeHandler(CallbackHandler):
    exact = (
        BotCallbackText.TOGGLE_FORWARD_VIDEO,
        BotCallbackText.TOGGLE_FORWARD_PHOTO,
        BotCallbackText.TOGGLE_FORWARD_AUDIO,
        BotCallbackText.TOGGLE_FORWARD_VOICE,
        BotCallbackText.TOGGLE_FORWARD_ANIMATION,
        BotCallbackText.TOGGLE_FORWARD_DOCUMENT,
        BotCallbackText.TOGGLE_FORWARD_TEXT,
        BotCallbackText.TOGGLE_FORWARD_VIDEO_NOTE,
        BotCallbackText.TOGGLE_FORWARD_LIVE_PHOTO
    )

    async def handle(self, ctx: CallbackContext) -> None:
        downloader = ctx.downloader
        query = ctx.query
        kb = ctx.kb
        try:
            if ctx.data == BotCallbackText.TOGGLE_FORWARD_VIDEO:
                self.__toggle_forward_type(downloader, 'video')
            elif ctx.data == BotCallbackText.TOGGLE_FORWARD_PHOTO:
                self.__toggle_forward_type(downloader, 'photo')
            elif ctx.data == BotCallbackText.TOGGLE_FORWARD_AUDIO:
                self.__toggle_forward_type(downloader, 'audio')
            elif ctx.data == BotCallbackText.TOGGLE_FORWARD_VOICE:
                self.__toggle_forward_type(downloader, 'voice')
            elif ctx.data == BotCallbackText.TOGGLE_FORWARD_ANIMATION:
                self.__toggle_forward_type(downloader, 'animation')
            elif ctx.data == BotCallbackText.TOGGLE_FORWARD_DOCUMENT:
                self.__toggle_forward_type(downloader, 'document')
            elif ctx.data == BotCallbackText.TOGGLE_FORWARD_TEXT:
                self.__toggle_forward_type(downloader, 'text')
            elif ctx.data == BotCallbackText.TOGGLE_FORWARD_VIDEO_NOTE:
                self.__toggle_forward_type(downloader, 'video_note')
            elif ctx.data == BotCallbackText.TOGGLE_FORWARD_LIVE_PHOTO:
                self.__toggle_forward_type(downloader, 'live_photo')
            downloader.gc.save_config(downloader.gc.config)
            await kb.toggle_forward_setting_button(downloader.gc.config)
        except ValueError:
            await query.message.reply_text(_('⚠️Select at least one forward type'))
        except Exception as e:
            await query.message.reply_text(_('Forward settings failed.\n(See the terminal for details)'))
            log.error(_('Forward settings failed due to "{error}"').format(error=e))

    @staticmethod
    def __toggle_forward_type(downloader, param):
        forward_type = downloader.gc.config.get('forward_type', downloader.gc.default_forward_type_nesting)
        status = downloader.gc.get_nesting_config(
            default_nesting=downloader.gc.default_forward_type_nesting, param='forward_type', nesting_param=param)
        if list(forward_type.values()).count(True) == 1 and status:
            raise ValueError
        forward_type[param] = not status
        f_s = _('Disable') if status else _('Enable')
        f_p = _('Forward for "{f_s}" {param}.').format(f_s=f_s, param=param)
        console.log(f_p, style='#FF4689')
        log.info(f_p)


class AuthUserHandler(CallbackHandler):
    prefixes = (BotCallbackText.REMOVE_AUTH_USER,)

    async def handle(self, ctx: CallbackContext) -> None:
        bot = ctx.downloader
        query = ctx.query
        uid = int(ctx.data.split('_')[-1])
        if uid not in bot.gc.authorized_users:
            try:
                await query.message.edit_text(
                    rich_message=pyrogram.types.InputRichMessage(
                        blocks=[
                            pyrogram.types.InputRichBlockSectionHeading(
                                text=rich_text(_('User `{uid}` is no longer authorized.').format(uid=uid)),
                                size=3
                            ),
                            *bot.menu_keyboard('auth')
                        ],
                        skip_entity_detection=True
                    )
                )
            except MessageNotModified:
                pass
            return None
        # 热移除:实时从过滤器与配置中剔除,并持久化。
        bot.gc.authorized_users.remove(uid)
        root_id = bot.root[0] if bot.root else None
        if uid != root_id and uid in bot.root:
            bot.root.remove(uid)
        bot.gc.config['authorized_users'] = bot.gc.authorized_users
        bot.gc.save_config(bot.gc.config)
        p = _('Removed authorized user: "{uid}".').format(uid=uid)
        # 移除结果直接显示在text中,并复位为授权用户菜单(添加/移除、查看、返回)。
        try:
            await query.message.edit_text(
                rich_message=pyrogram.types.InputRichMessage(
                    blocks=[
                        pyrogram.types.InputRichBlockSectionHeading(
                            text=rich_text(_('✅User `{uid}` authorization removed.').format(uid=uid)),
                            size=3
                        ),
                        *bot.menu_keyboard('auth')
                    ],
                    skip_entity_detection=True
                )
            )
        except MessageNotModified:
            pass
        log.info(_('{prefix}Current authorized users: "{users}".').format(prefix=p, users=bot.gc.authorized_users))


class ListenRemoveHandler(CallbackHandler):
    exact = (BotCallbackText.REMOVE_LISTEN_FORWARD,)
    prefixes = (BotCallbackText.REMOVE_LISTEN_DOWNLOAD,)

    async def handle(self, ctx: CallbackContext) -> None:
        downloader = ctx.downloader
        query = ctx.query
        data = ctx.data
        if data.startswith(BotCallbackText.REMOVE_LISTEN_DOWNLOAD):
            args = data.split()
            link = args[1]
            downloader.app.client.remove_handler(downloader.listen_download_chat.get(link))
            downloader.listen_download_chat.pop(link)
            downloader.listen_download_owner.pop(link, None)
            try:
                await query.message.edit_text(
                    rich_message=pyrogram.types.InputRichMessage(
                        blocks=[
                            pyrogram.types.InputRichBlockParagraph(
                                text=rich_text(link)
                            ),
                            *KeyboardButton.single_button(
                                text=_(BotButton.ALREADY_REMOVE), callback_data=BotCallbackText.NULL
                            )
                        ],
                        skip_entity_detection=True
                    )
                )
            except MessageNotModified:
                pass
            p = _('Listen-and-download removed, channel link: "{link}".').format(link=link)
            console.log(p, style='#FF4689')
            log.info(_('{prefix}Current listen download info: "{info}".').format(
                prefix=p,
                info=list(downloader.listen_download_chat)
            ))
            return None
        meta = downloader.cd.data.pop(query.message.id, None)
        if not isinstance(meta, dict):
            return None
        link = meta.get('link')
        downloader.app.client.remove_handler(downloader.listen_forward_chat.get(link))
        downloader.listen_forward_chat.pop(link)
        downloader.listen_forward_owner.pop(link, None)
        m = link.split()
        joined = ' -> '.join(m)
        p = _('Listen-and-forward removed, forward rule: "{rule}".').format(rule=joined)
        try:
            await query.message.edit_text(
                rich_message=pyrogram.types.InputRichMessage(
                    blocks=[
                        pyrogram.types.InputRichBlockParagraph(
                            text=rich_text(' ➡️ '.join(m))
                        ),
                        *KeyboardButton.single_button(
                            text=_(BotButton.ALREADY_REMOVE), callback_data=BotCallbackText.NULL
                        )
                    ],
                    skip_entity_detection=True
                )
            )
        except MessageNotModified:
            pass
        console.log(p, style='#FF4689')
        log.info(_('{prefix}Current listen-and-forward info: "{info}".').format(
            prefix=p,
            info=list(downloader.listen_forward_chat)
        ))


class DownloadChatHandler(CallbackHandler):
    exact = (
        BotCallbackText.DOWNLOAD_CHAT_FILTER,
        BotCallbackText.DOWNLOAD_CHAT_DATE_FILTER,
        BotCallbackText.DOWNLOAD_CHAT_DTYPE_FILTER,
        BotCallbackText.DOWNLOAD_CHAT_KEYWORD_FILTER,
        BotCallbackText.DOWNLOAD_CHAT_TOPIC_FILTER,
        BotCallbackText.TOPIC_ENABLE_ALL,
        BotCallbackText.TOPIC_DISABLE_ALL,
        BotCallbackText.TOGGLE_DOWNLOAD_CHAT_DTYPE_VIDEO,
        BotCallbackText.TOGGLE_DOWNLOAD_CHAT_DTYPE_PHOTO,
        BotCallbackText.TOGGLE_DOWNLOAD_CHAT_DTYPE_AUDIO,
        BotCallbackText.TOGGLE_DOWNLOAD_CHAT_DTYPE_VOICE,
        BotCallbackText.TOGGLE_DOWNLOAD_CHAT_DTYPE_ANIMATION,
        BotCallbackText.TOGGLE_DOWNLOAD_CHAT_DTYPE_DOCUMENT,
        BotCallbackText.TOGGLE_DOWNLOAD_CHAT_DTYPE_VIDEO_NOTE,
        BotCallbackText.TOGGLE_DOWNLOAD_CHAT_DTYPE_LIVE_PHOTO,
        BotCallbackText.TOGGLE_DOWNLOAD_CHAT_COMMENT,
        BotCallbackText.TOGGLE_MATCH_FILE_NAME,
        BotCallbackText.TOGGLE_CASE_SENSITIVE,
        BotCallbackText.TOGGLE_MATCH_CAPTION,
        BotCallbackText.DOWNLOAD_CHAT_ID,
        BotCallbackText.DOWNLOAD_CHAT_ID_CANCEL,
        BotCallbackText.FILTER_START_DATE,
        BotCallbackText.FILTER_END_DATE,
        BotCallbackText.CONFIRM_KEYWORD,
        BotCallbackText.CANCEL_KEYWORD_INPUT
    )
    prefixes = (
        BotCallbackText.CANCEL_AND_RETURN,
        BotCallbackPrefix.TIME_INC,
        BotCallbackPrefix.TIME_DEC,
        BotCallbackPrefix.SET_TIME,
        BotCallbackPrefix.SET_SPECIFIC_TIME,
        BotCallbackPrefix.ADJUST_STEP,
        BotCallbackPrefix.SELECT_YEAR,
        BotCallbackPrefix.SET_YEAR,
        BotCallbackPrefix.SELECT_MONTH,
        BotCallbackPrefix.SET_MONTH,
        BotCallbackPrefix.DROP_KEYWORD,
        BotCallbackPrefix.IGNORE_KEYWORD,
        BotCallbackPrefix.TOGGLE_TOPIC,
        BotCallbackPrefix.TOPIC_PAGE,
        BotCallbackPrefix.TOPIC_RANGE
    )

    def match(self, data: str) -> bool:
        # 回调数据形如"{压缩后的回调数据}|{频道id}",先剥离任务身份再匹配。
        payload, _task = parse_task_callback(data)
        return (
                payload in self.exact
                or payload.startswith(self.prefixes)
                or payload == BotCallbackText.DOWNLOAD_CHAT_ID
        )

    async def handle(self, ctx: CallbackContext) -> None:
        downloader = ctx.downloader
        query = ctx.query
        kb = ctx.kb
        # 剥离挂载的任务身份:回调数据形如"{压缩后的回调数据}|{频道id}"。
        data, task = parse_task_callback(ctx.data)
        user_id = query.from_user.id
        # 回调数据必带任务身份,取不到的只可能是升级前的历史按钮,其任务已随重启清空,直接忽略。
        chat_id = resolve_chat_id(downloader.download_chat_filter, task)
        if chat_id is None or chat_id not in downloader.download_chat_filter:
            return None
        has_topic: bool = bool(downloader.download_chat_filter[chat_id].get('topic'))
        if data in (BotCallbackText.DOWNLOAD_CHAT_ID, BotCallbackText.DOWNLOAD_CHAT_ID_CANCEL):
            downloader.adding_keywords.pop(chat_id, None)
            downloader.add_keyword_mode_handler(
                chat_id=user_id,
                task_chat_id=chat_id,
                callback_query=query,
                callback_prompt=partial(self.__filter_prompt, downloader, chat_id),
                enable=False
            )
            if data == BotCallbackText.DOWNLOAD_CHAT_ID:
                # 点击执行任务时统一打印记录download_chat配置的字典,无论是否使用关键词,便于核对本次任务的筛选条件。
                log.info(_('Executing /download_chat task, current filter config: "{filter}".').format(
                    filter=downloader.download_chat_filter
                ))
                # 仅任务结束(返回列表,含零匹配的空列表)才清除配置;运行时异常保留配置与原菜单,便于直接重试。
                if await downloader.download_chat(chat_id=chat_id, callback_query=query) is not None:
                    self.__remove_chat_id(downloader, chat_id)
                    # 仅当指针指向本次结束的任务时才清理,避免误清同一用户的其它任务。
                    if downloader.download_chat_active.get(user_id) == chat_id:
                        downloader.download_chat_active.pop(user_id, None)
            elif data == BotCallbackText.DOWNLOAD_CHAT_ID_CANCEL:
                self.__remove_chat_id(downloader, chat_id)
                # 仅当指针指向本次结束的任务时才清理,避免误清同一用户的其它任务。
                if downloader.download_chat_active.get(user_id) == chat_id:
                    downloader.download_chat_active.pop(user_id, None)
                await query.message.edit_text(
                    rich_message=pyrogram.types.InputRichMessage(
                        blocks=[
                            pyrogram.types.InputRichBlockParagraph(
                                text=rich_text(extract_message_text(query.message))
                            ),
                            *kb.single_button(
                                text=_(BotButton.TASK_CANCEL),
                                callback_data=BotCallbackText.NULL
                            )
                        ],
                        skip_entity_detection=True
                    )
                )
        elif data.startswith(BotCallbackText.CANCEL_AND_RETURN):
            # 取消并返回:把当前编辑端恢复到进入日历时的快照值,另一端不动。
            dtype = data.rsplit('_', 1)[-1]
            date_type = f'{dtype}_date'
            snapshot_field = f'{date_type}_snapshot'
            date_range: DateRangeFilter = downloader.download_chat_filter[chat_id]['date_range']
            setattr(date_range, date_type, getattr(date_range, snapshot_field))
            setattr(date_range, snapshot_field, None)
            try:
                await query.message.edit_text(
                    rich_message=pyrogram.types.InputRichMessage(
                        blocks=[
                            pyrogram.types.InputRichBlockParagraph(
                                text=rich_text(self.__filter_prompt(downloader, chat_id))
                            ),
                            *attach_task(kb.filter_date_range_button(), chat_id)
                        ],
                        skip_entity_detection=True
                    )
                )
            except MessageNotModified:
                pass
        elif data in (BotCallbackText.DOWNLOAD_CHAT_FILTER, BotCallbackText.DOWNLOAD_CHAT_DATE_FILTER):
            if data == BotCallbackText.DOWNLOAD_CHAT_DATE_FILTER:
                start_time, end_time = self.__get_update_time(downloader, chat_id)
                if not await self.__verification_time(query, start_time, end_time):
                    return None
                # 确认日期后清除两端快照,取消操作不再可回退。
                date_range: DateRangeFilter = downloader.download_chat_filter[chat_id]['date_range']
                date_range.start_date_snapshot = None
                date_range.end_date_snapshot = None
            try:
                await query.message.edit_text(
                    rich_message=pyrogram.types.InputRichMessage(
                        blocks=[
                            pyrogram.types.InputRichBlockParagraph(
                                text=rich_text(self.__filter_prompt(downloader, chat_id))
                            ),
                            *attach_task(
                                kb.download_chat_filter_button(
                                    downloader.download_chat_filter[chat_id]['comment'], has_topic
                                ) if data == BotCallbackText.DOWNLOAD_CHAT_FILTER else kb.filter_date_range_button(),
                                chat_id
                            )
                        ],
                        skip_entity_detection=True
                    )
                )
            except MessageNotModified:
                pass  # 菜单内容未变化(如重复设置同一日期),属良性no-op。
        elif data in (BotCallbackText.FILTER_START_DATE, BotCallbackText.FILTER_END_DATE):
            dtype = None
            date_type = ''
            p_s_d = ''
            if data == BotCallbackText.FILTER_START_DATE:
                dtype = CalenderKeyboard.START_TIME_BUTTON
                date_type = 'start_date'
                p_s_d = _('Start')
            elif data == BotCallbackText.FILTER_END_DATE:
                dtype = CalenderKeyboard.END_TIME_BUTTON
                date_type = 'end_date'
                p_s_d = _('End')
            # 进入日历时快照当前端的值,供"取消并返回"恢复;另一端不动。
            date_range: DateRangeFilter = downloader.download_chat_filter[chat_id]['date_range']
            setattr(date_range, f'{date_type}_snapshot', getattr(date_range, date_type))
            # 已选过日期时,日历直接跳到选中日期所在的年月,并绿色标记那一天。
            start_time, end_time = self.__get_update_time(downloader, chat_id)
            selected_time = start_time if data == BotCallbackText.FILTER_START_DATE else end_time
            selected_date = None
            year = datetime.datetime.now().year
            month = datetime.datetime.now().month
            if isinstance(selected_time, datetime.datetime):
                selected_date = selected_time.strftime('%Y-%m-%d %H:%M:%S')
                year = selected_time.year
                month = selected_time.month
            await kb.calendar_keyboard(
                dtype=dtype,
                year=year,
                month=month,
                selected_date=selected_date,
                chat_id=chat_id,
                text=_('📅Select {p_s_d} date:\n{filter_prompt}').format(
                    p_s_d=p_s_d,
                    filter_prompt=self.__filter_prompt(downloader, chat_id)
                )
            )
        elif data.startswith('adjust_step_'):
            parts = data.split('_')
            dtype = parts[-2]
            current_step = int(parts[-1])
            step_sequence = [1, 2, 5, 10, 15, 20]
            current_index = step_sequence.index(current_step)
            next_index = (current_index + 1) % len(step_sequence)
            new_step = step_sequence[next_index]
            date_range: DateRangeFilter = downloader.download_chat_filter[chat_id]['date_range']
            date_range.adjust_step = new_step
            current_date = datetime.datetime.fromtimestamp(
                getattr(date_range, f'{dtype}_date')
            ).strftime('%Y-%m-%d %H:%M:%S')
            await query.message.edit_text(
                rich_message=pyrogram.types.InputRichMessage(
                    blocks=[
                        pyrogram.types.InputRichBlockParagraph(
                            text=rich_text(extract_message_text(query.message))
                        ),
                        *attach_task(
                            kb.time_keyboard(
                                dtype=dtype,
                                date=current_date,
                                adjust_step=new_step
                            ),
                            chat_id
                        )
                    ],
                    skip_entity_detection=True
                )
            )
        elif data.startswith(('time_inc_', 'time_dec_')):
            parts = data.split('_')
            dtype = None
            if 'start' in data:
                dtype = CalenderKeyboard.START_TIME_BUTTON
            elif 'end' in data:
                dtype = CalenderKeyboard.END_TIME_BUTTON
            if 'month' in data:
                year = int(parts[-2])
                month = int(parts[-1])
                start_time, end_time = self.__get_update_time(downloader, chat_id)
                selected_time = start_time if dtype == CalenderKeyboard.START_TIME_BUTTON else end_time
                selected_date = selected_time.strftime('%Y-%m-%d %H:%M:%S') if isinstance(
                    selected_time,
                    datetime.datetime
                ) else None
                await kb.calendar_keyboard(year=year, month=month, dtype=dtype, selected_date=selected_date,
                                           chat_id=chat_id)
                log.info(_('Date switched to {year} year, {month} month.').format(year=year, month=month))
        elif data.startswith(BotCallbackPrefix.SELECT_YEAR):
            # 打开年份选择键盘,回调数据形如"select_year_{start|end}_{页面中心年}_{当前月}_{选中年份}"。
            parts = data.split('_')
            dtype = None
            if 'start' in data:
                dtype = CalenderKeyboard.START_TIME_BUTTON
            elif 'end' in data:
                dtype = CalenderKeyboard.END_TIME_BUTTON
            try:
                year = int(parts[-3])
                month = int(parts[-2])
                selected_year = int(parts[-1])
            except ValueError:
                # 兼容缺少选中年份参数的旧回调数据,此时选中年份即页面中心年。
                year = int(parts[-2])
                month = int(parts[-1])
                selected_year = year
            await kb.year_keyboard(dtype=dtype, year=year, month=month, selected_year=selected_year, chat_id=chat_id)
            log.info(_('Opened year selection, selected year: {year}, selected month: {month} month.').format(
                year=selected_year,
                month=month
            ))
        elif data.startswith(BotCallbackPrefix.SET_YEAR):
            # 选定年份后回到日历视图,回调数据形如"set_year_{start|end}_{所选年}_{当前月}"。
            parts = data.split('_')
            dtype = None
            if 'start' in data:
                dtype = CalenderKeyboard.START_TIME_BUTTON
            elif 'end' in data:
                dtype = CalenderKeyboard.END_TIME_BUTTON
            year = int(parts[-2])
            month = int(parts[-1])
            start_time, end_time = self.__get_update_time(downloader, chat_id)
            selected_time = start_time if dtype == CalenderKeyboard.START_TIME_BUTTON else end_time
            selected_date = selected_time.strftime('%Y-%m-%d %H:%M:%S') if isinstance(
                selected_time,
                datetime.datetime
            ) else None
            await kb.calendar_keyboard(
                year=year,
                month=month,
                dtype=dtype,
                selected_date=selected_date,
                chat_id=chat_id
            )
            log.info(_('Date switched to {year} year, {month} month.').format(year=year, month=month))
        elif data.startswith(BotCallbackPrefix.SELECT_MONTH):
            # 点击年份后打开月份选择,回调数据形如"select_month_{start|end}_{所选年}_{当前月}"。
            parts = data.split('_')
            dtype = None
            if 'start' in data:
                dtype = CalenderKeyboard.START_TIME_BUTTON
            elif 'end' in data:
                dtype = CalenderKeyboard.END_TIME_BUTTON
            year = int(parts[-2])
            month = int(parts[-1])
            await kb.month_keyboard(dtype=dtype, year=year, month=month, chat_id=chat_id)
            log.info(
                _('Opened month selection, selected year: {year}, selected month: {month} month.').format(
                    year=year,
                    month=month
                )
            )
        elif data.startswith(BotCallbackPrefix.SET_MONTH):
            # 选定月份后回到日历,回调数据形如set_month_{start|end}_{所选年}_{所选月}。
            parts = data.split('_')
            dtype = None
            if 'start' in data:
                dtype = CalenderKeyboard.START_TIME_BUTTON
            elif 'end' in data:
                dtype = CalenderKeyboard.END_TIME_BUTTON
            year = int(parts[-2])
            month = int(parts[-1])
            start_time, end_time = self.__get_update_time(downloader, chat_id)
            selected_time = start_time if dtype == CalenderKeyboard.START_TIME_BUTTON else end_time
            selected_date = selected_time.strftime('%Y-%m-%d %H:%M:%S') if isinstance(
                selected_time,
                datetime.datetime
            ) else None
            await kb.calendar_keyboard(
                year=year,
                month=month,
                dtype=dtype,
                selected_date=selected_date,
                chat_id=chat_id
            )
            log.info(_('Date switched to {year} year, {month} month.').format(year=year, month=month))
        elif data.startswith(('set_time_', 'set_specific_time_')):
            parts = data.split('_')
            date = parts[-1]
            dtype = parts[-2]
            date_type = ''
            p_s_d = ''
            timestamp = datetime.datetime.timestamp(datetime.datetime.strptime(date, '%Y-%m-%d %H:%M:%S'))
            if 'start' in data:
                date_type = 'start_date'
                p_s_d = _('Start')
            elif 'end' in data:
                date_type = 'end_date'
                p_s_d = _('End')
            setattr(downloader.download_chat_filter[chat_id]['date_range'], date_type, timestamp)
            try:
                await query.message.edit_text(
                    rich_message=pyrogram.types.InputRichMessage(
                        blocks=[
                            pyrogram.types.InputRichBlockParagraph(text=rich_text(_(
                                '📅Select {p_s_d} date:\n{filter_prompt}'
                            ).format(
                                p_s_d=p_s_d,
                                filter_prompt=self.__filter_prompt(downloader, chat_id)
                            ))),
                            *attach_task(
                                kb.time_keyboard(
                                    dtype=dtype,
                                    date=date,
                                    adjust_step=downloader.download_chat_filter[chat_id]['date_range'].adjust_step
                                ),
                                chat_id
                            )
                        ],
                        skip_entity_detection=True
                    )
                )
            except MessageNotModified:
                pass
            start_time, end_time = self.__get_update_time(downloader, chat_id)
            date_range: DateRangeFilter = downloader.download_chat_filter[chat_id]['date_range']
            log.info(
                _('Date setting, start date: {start}, end date: {end}, DateRangeFilter instance: "{date_range}".').format(
                    start=start_time,
                    end=end_time,
                    date_range=date_range
                ))
        elif data.startswith(('drop_keyword_', 'ignore_keyword')):
            if data.startswith('drop_keyword_'):
                # 回调数据只携带关键词在列表中的下标,避免超长关键词把callback_data撑破64字节限制。
                keyword_list: list = downloader.adding_keywords.get(chat_id, [])
                try:
                    keyword_index: int = int(data.split('_')[-1])
                except ValueError:  # 历史按钮携带的是关键词原文而非下标,直接忽略。
                    keyword_index = -1
                if 0 <= keyword_index < len(keyword_list):
                    keyword = keyword_list[keyword_index]
                    downloader.download_chat_filter.get(chat_id, {}).get('keyword', KeywordFilter()).keyword.pop(
                        keyword, None)
                    keyword_list.remove(keyword)
            try:
                await query.message.edit_text(
                    rich_message=pyrogram.types.InputRichMessage(
                        blocks=[
                            pyrogram.types.InputRichBlockParagraph(
                                text=rich_text(self.__filter_prompt(downloader, chat_id))
                            ),
                            *attach_task(
                                KeyboardButton.keyword_filter_button(
                                    downloader.adding_keywords.get(chat_id, []),
                                    match_caption=downloader.download_chat_filter[chat_id]['keyword'].match_caption,
                                    match_file_name=downloader.download_chat_filter[chat_id]['keyword'].match_file_name,
                                    case_sensitive=downloader.download_chat_filter[chat_id]['keyword'].case_sensitive
                                ),
                                chat_id
                            )
                        ],
                        skip_entity_detection=True
                    )
                )
            except MessageNotModified:
                pass
        elif data in (
                BotCallbackText.DOWNLOAD_CHAT_DTYPE_FILTER,
                BotCallbackText.TOGGLE_DOWNLOAD_CHAT_DTYPE_VIDEO,
                BotCallbackText.TOGGLE_DOWNLOAD_CHAT_DTYPE_PHOTO,
                BotCallbackText.TOGGLE_DOWNLOAD_CHAT_DTYPE_AUDIO,
                BotCallbackText.TOGGLE_DOWNLOAD_CHAT_DTYPE_VOICE,
                BotCallbackText.TOGGLE_DOWNLOAD_CHAT_DTYPE_ANIMATION,
                BotCallbackText.TOGGLE_DOWNLOAD_CHAT_DTYPE_DOCUMENT,
                BotCallbackText.TOGGLE_DOWNLOAD_CHAT_DTYPE_VIDEO_NOTE,
                BotCallbackText.TOGGLE_DOWNLOAD_CHAT_DTYPE_LIVE_PHOTO
        ):
            try:
                if data == BotCallbackText.TOGGLE_DOWNLOAD_CHAT_DTYPE_VIDEO:
                    self.__toggle_download_chat_dtype(downloader, chat_id, 'video')
                elif data == BotCallbackText.TOGGLE_DOWNLOAD_CHAT_DTYPE_PHOTO:
                    self.__toggle_download_chat_dtype(downloader, chat_id, 'photo')
                elif data == BotCallbackText.TOGGLE_DOWNLOAD_CHAT_DTYPE_AUDIO:
                    self.__toggle_download_chat_dtype(downloader, chat_id, 'audio')
                elif data == BotCallbackText.TOGGLE_DOWNLOAD_CHAT_DTYPE_VOICE:
                    self.__toggle_download_chat_dtype(downloader, chat_id, 'voice')
                elif data == BotCallbackText.TOGGLE_DOWNLOAD_CHAT_DTYPE_ANIMATION:
                    self.__toggle_download_chat_dtype(downloader, chat_id, 'animation')
                elif data == BotCallbackText.TOGGLE_DOWNLOAD_CHAT_DTYPE_DOCUMENT:
                    self.__toggle_download_chat_dtype(downloader, chat_id, 'document')
                elif data == BotCallbackText.TOGGLE_DOWNLOAD_CHAT_DTYPE_VIDEO_NOTE:
                    self.__toggle_download_chat_dtype(downloader, chat_id, 'video_note')
                elif data == BotCallbackText.TOGGLE_DOWNLOAD_CHAT_DTYPE_LIVE_PHOTO:
                    self.__toggle_download_chat_dtype(downloader, chat_id, 'live_photo')
                await query.message.edit_text(
                    rich_message=pyrogram.types.InputRichMessage(
                        blocks=[
                            pyrogram.types.InputRichBlockParagraph(
                                text=rich_text(self.__filter_prompt(downloader, chat_id))
                            ),
                            *attach_task(
                                kb.toggle_download_chat_type_filter_button(
                                    downloader.download_chat_filter[chat_id]
                                ),
                                chat_id
                            )
                        ],
                        skip_entity_detection=True
                    )
                )
            except MessageNotModified:
                pass
            except ValueError:
                await query.message.reply_text(_('⚠️Select at least one download type'))
            except Exception as e:
                await query.message.reply_text(_('Download type settings failed.\n(See the terminal for details)'))
                log.error(_('Download type settings failed due to "{error}"').format(
                    error=e
                ), exc_info=True)
        elif data in (
                BotCallbackText.DOWNLOAD_CHAT_KEYWORD_FILTER,
                BotCallbackText.CONFIRM_KEYWORD,
                BotCallbackText.CANCEL_KEYWORD_INPUT
        ):
            if data == BotCallbackText.DOWNLOAD_CHAT_KEYWORD_FILTER:
                # 同一用户同时只保留一个输入模式,从其它任务切换过来时提示归属,避免关键词被误写到上一个任务。
                previous = downloader.keyword_handlers.get(user_id)
                switched: bool = previous is not None and previous[0] != chat_id
                panel_text: str = self.__filter_prompt(downloader, chat_id)
                if switched:
                    panel_text = _(
                        '{panel_text}\n⚠️Keyword input has switched to this task, subsequent input will be written to this task.').format(
                        panel_text=panel_text
                    )
                try:
                    await query.message.edit_text(
                        rich_message=pyrogram.types.InputRichMessage(
                            blocks=[
                                pyrogram.types.InputRichBlockParagraph(
                                    text=rich_text(panel_text)
                                ),
                                *attach_task(
                                    kb.keyword_filter_button(
                                        downloader.adding_keywords.get(chat_id, []),
                                        match_caption=downloader.download_chat_filter[chat_id][
                                            'keyword'].match_caption,
                                        match_file_name=downloader.download_chat_filter[chat_id][
                                            'keyword'].match_file_name,
                                        case_sensitive=downloader.download_chat_filter[chat_id][
                                            'keyword'].case_sensitive
                                    ),
                                    chat_id
                                )
                            ],
                            skip_entity_detection=True
                        )
                    )
                except MessageNotModified:
                    pass
                downloader.add_keyword_mode_handler(
                    enable=True,
                    chat_id=user_id,
                    task_chat_id=chat_id,
                    callback_query=query,
                    callback_prompt=partial(self.__filter_prompt, downloader, chat_id)
                )
            elif data == BotCallbackText.CONFIRM_KEYWORD:
                downloader.add_keyword_mode_handler(
                    enable=False,
                    chat_id=user_id,
                    task_chat_id=chat_id,
                    callback_query=query,
                    callback_prompt=partial(self.__filter_prompt, downloader, chat_id)
                )
                try:
                    await query.message.edit_text(
                        rich_message=pyrogram.types.InputRichMessage(
                            blocks=[
                                pyrogram.types.InputRichBlockParagraph(
                                    text=rich_text(self.__filter_prompt(downloader, chat_id))
                                ),
                                *attach_task(
                                    kb.download_chat_filter_button(
                                        include_comment=downloader.download_chat_filter[chat_id]['comment'],
                                        has_topic=has_topic
                                    ),
                                    chat_id
                                )
                            ],
                            skip_entity_detection=True
                        )
                    )
                except MessageNotModified:
                    pass
            elif data == BotCallbackText.CANCEL_KEYWORD_INPUT:
                downloader.adding_keywords.pop(chat_id, None)
                downloader.add_keyword_mode_handler(
                    enable=False,
                    chat_id=user_id,
                    task_chat_id=chat_id,
                    callback_query=query,
                    callback_prompt=partial(self.__filter_prompt, downloader, chat_id)
                )
                downloader.download_chat_filter[chat_id]['keyword'].keyword.clear()
                try:
                    await query.message.edit_text(
                        rich_message=pyrogram.types.InputRichMessage(
                            blocks=[
                                pyrogram.types.InputRichBlockParagraph(
                                    text=rich_text(self.__filter_prompt(downloader, chat_id))
                                ),
                                *attach_task(
                                    kb.download_chat_filter_button(
                                        include_comment=downloader.download_chat_filter[chat_id]['comment'],
                                        has_topic=has_topic
                                    ),
                                    chat_id
                                )
                            ],
                            skip_entity_detection=True
                        )
                    )
                except MessageNotModified:
                    pass
        elif data == BotCallbackText.TOGGLE_MATCH_FILE_NAME:
            keyword_config = downloader.download_chat_filter[chat_id]['keyword']
            status = keyword_config.match_file_name
            # 标题与文件名至少保留一个参与匹配,否则关键词无法命中任何内容。
            if status and not keyword_config.match_caption:
                await query.message.reply_text(
                    _('⚠️Select at least one keyword matching condition (caption or file name)'))
                return None
            keyword_config.match_file_name = not status
            try:
                await query.message.edit_text(
                    rich_message=pyrogram.types.InputRichMessage(
                        blocks=[
                            pyrogram.types.InputRichBlockParagraph(
                                text=rich_text(self.__filter_prompt(downloader, chat_id))
                            ),
                            *attach_task(
                                kb.keyword_filter_button(
                                    downloader.adding_keywords.get(chat_id, []),
                                    match_caption=downloader.download_chat_filter[chat_id]['keyword'].match_caption,
                                    match_file_name=downloader.download_chat_filter[chat_id]['keyword'].match_file_name,
                                    case_sensitive=downloader.download_chat_filter[chat_id]['keyword'].case_sensitive
                                ),
                                chat_id
                            )
                        ],
                        skip_entity_detection=True
                    )
                )
            except MessageNotModified:
                pass
        elif data == BotCallbackText.TOGGLE_CASE_SENSITIVE:
            status = downloader.download_chat_filter[chat_id]['keyword'].case_sensitive
            downloader.download_chat_filter[chat_id]['keyword'].case_sensitive = not status
            try:
                await query.message.edit_text(
                    rich_message=pyrogram.types.InputRichMessage(
                        blocks=[
                            pyrogram.types.InputRichBlockParagraph(
                                text=rich_text(self.__filter_prompt(downloader, chat_id))
                            ),
                            *attach_task(
                                kb.keyword_filter_button(
                                    downloader.adding_keywords.get(chat_id, []),
                                    match_caption=downloader.download_chat_filter[chat_id]['keyword'].match_caption,
                                    match_file_name=downloader.download_chat_filter[chat_id]['keyword'].match_file_name,
                                    case_sensitive=downloader.download_chat_filter[chat_id]['keyword'].case_sensitive
                                ),
                                chat_id
                            )
                        ],
                        skip_entity_detection=True
                    )
                )
            except MessageNotModified:
                pass
        elif data == BotCallbackText.TOGGLE_MATCH_CAPTION:
            keyword_config = downloader.download_chat_filter[chat_id]['keyword']
            status = keyword_config.match_caption
            # 标题与文件名至少保留一个参与匹配,否则关键词无法命中任何内容。
            if status and not keyword_config.match_file_name:
                await query.message.reply_text(
                    _('⚠️Select at least one keyword matching condition (caption or file name)'))
                return None
            keyword_config.match_caption = not status
            try:
                await query.message.edit_text(
                    rich_message=pyrogram.types.InputRichMessage(
                        blocks=[
                            pyrogram.types.InputRichBlockParagraph(
                                text=rich_text(self.__filter_prompt(downloader, chat_id))
                            ),
                            *attach_task(
                                kb.keyword_filter_button(
                                    downloader.adding_keywords.get(chat_id, []),
                                    match_caption=downloader.download_chat_filter[chat_id]['keyword'].match_caption,
                                    match_file_name=downloader.download_chat_filter[chat_id]['keyword'].match_file_name,
                                    case_sensitive=downloader.download_chat_filter[chat_id]['keyword'].case_sensitive
                                ),
                                chat_id
                            )
                        ],
                        skip_entity_detection=True
                    )
                )
            except MessageNotModified:
                pass
        elif data == BotCallbackText.TOGGLE_DOWNLOAD_CHAT_COMMENT:
            status = downloader.download_chat_filter[chat_id]['comment']
            downloader.download_chat_filter[chat_id]['comment'] = not status
            try:
                await query.message.edit_text(
                    rich_message=pyrogram.types.InputRichMessage(
                        blocks=[
                            pyrogram.types.InputRichBlockParagraph(
                                text=rich_text(self.__filter_prompt(downloader, chat_id))
                            ),
                            *attach_task(
                                kb.download_chat_filter_button(
                                    downloader.download_chat_filter[chat_id]['comment'], has_topic
                                ),
                                chat_id
                            )
                        ],
                        skip_entity_detection=True
                    )
                )
            except MessageNotModified:
                pass
        elif (data == BotCallbackText.DOWNLOAD_CHAT_TOPIC_FILTER
              or data in (BotCallbackText.TOPIC_ENABLE_ALL, BotCallbackText.TOPIC_DISABLE_ALL)
              or data.startswith(BotCallbackPrefix.TOGGLE_TOPIC)
              or data.startswith(BotCallbackPrefix.TOPIC_PAGE)
              or data.startswith(BotCallbackPrefix.TOPIC_RANGE)):
            topic: dict = downloader.download_chat_filter[chat_id]['topic']
            if not topic:
                return None
            # 页码随任务配置存放:任务结束/取消时__remove_chat_id整体释放,按chat_id天然隔离多任务并发。
            filter_config: dict = downloader.download_chat_filter[chat_id]
            page: int = filter_config.get('topic_page', 1)
            if data.startswith(BotCallbackPrefix.TOPIC_PAGE):
                # 历史按钮或被截断的回调数据可能带非法页码,解析失败回退首页,避免整条命令报错。
                try:
                    page = int(data[len(BotCallbackPrefix.TOPIC_PAGE):])
                except ValueError:
                    page = 1
            if data in (BotCallbackText.TOPIC_ENABLE_ALL, BotCallbackText.TOPIC_DISABLE_ALL):
                # 批量开关作用于全部话题(跨页),全部打开即全部置True;
                # 全部关闭保留一个开启:优先id=1,
                # 无id=1时取按id升序第一个(这种情况理论不可达,因此后续的"全部关闭(但保留id为1的话题)"按钮中的括弧提示直接硬编码即可),
                # 保证excluded_topics不会覆盖全部话题,避免检索不到任何消息。
                if data == BotCallbackText.TOPIC_ENABLE_ALL:
                    for topic_key in topic:
                        topic[topic_key] = True
                else:
                    topic_keys_sorted = sorted(topic, key=lambda _key: int(_key.split('(')[0]))
                    keep_key = next(
                        (_key for _key in topic_keys_sorted if _key.split('(')[0] == '1'),
                        topic_keys_sorted[0]
                    )
                    for topic_key in topic:
                        topic[topic_key] = (topic_key == keep_key)
            elif data.startswith(BotCallbackPrefix.TOGGLE_TOPIC):
                topic_id = data[len(BotCallbackPrefix.TOGGLE_TOPIC):]
                topic_key = next((key for key in topic if key.split('(')[0] == topic_id), None)
                if topic_key:
                    # 至少保留一个开启的话题,否则没有消息可下载。
                    if topic[topic_key] and list(topic.values()).count(True) == 1:
                        await query.message.reply_text(_('⚠️Select at least one topic'))
                        return None
                    topic[topic_key] = not topic[topic_key]
            # 页码收敛与总页数统一由topic_filter_button给出,面板不再另算一套分页常量。
            topic_markup, page, total_pages = kb.topic_filter_button(topic, page)
            filter_config['topic_page'] = page
            if data.startswith(BotCallbackPrefix.TOPIC_RANGE):
                # 区间范围只由回调数据携带,不写入配置;非法/被截断的数据回退到全部页码。
                try:
                    parts = data[len(BotCallbackPrefix.TOPIC_RANGE):].split('_')
                    start, end = int(parts[0]), int(parts[1])
                except (ValueError, IndexError):
                    start, end = 1, total_pages
                markup = kb.topic_page_menu_button(total_pages, page, start, end)
                text = _('📄Select page (total {total_pages} pages, current page {page})').format(
                    total_pages=total_pages,
                    page=page
                )
            else:
                markup = topic_markup
                text = self.__filter_prompt(downloader, chat_id)
            try:
                await query.message.edit_text(
                    rich_message=pyrogram.types.InputRichMessage(
                        blocks=[
                            pyrogram.types.InputRichBlockParagraph(text=rich_text(text)),
                            *attach_task(markup, chat_id)
                        ],
                        skip_entity_detection=True
                    )
                )
            except MessageNotModified:
                pass

    @staticmethod
    def __get_update_time(downloader, chat_id):
        date_range: DateRangeFilter = downloader.download_chat_filter[chat_id]['date_range']
        start_timestamp = date_range.start_date
        end_timestamp = date_range.end_date
        start_time = datetime.datetime.fromtimestamp(start_timestamp) if start_timestamp else _('Earliest')
        end_time = datetime.datetime.fromtimestamp(end_timestamp) if end_timestamp else _('Latest')
        return start_time, end_time

    @staticmethod
    def __get_format_dtype(downloader, chat_id):
        dtype_filter = downloader.download_chat_filter[chat_id]['download_type']
        download_type = [dtype for dtype in DownloadType() if getattr(dtype_filter, dtype)]
        return ','.join([_(normalize_msgid(str(i))) for i in download_type])

    @staticmethod
    def __get_format_keywords(downloader, chat_id):
        keywords = downloader.download_chat_filter[chat_id]['keyword'].keyword
        if not keywords:
            return _('Not set')
        return format_limited_text(keywords.keys(), unit=_('keyword(s)'))

    @staticmethod
    def __get_format_comment_status(downloader, chat_id):
        status = downloader.download_chat_filter[chat_id]['comment']
        return _('On') if status else _('Off')

    @staticmethod
    def __remove_chat_id(downloader, chat_id):
        if chat_id in downloader.download_chat_filter:
            downloader.download_chat_filter.pop(chat_id)
            log.info(_('"{chat_id}" removed from "{filter}".').format(
                chat_id=chat_id,
                filter=downloader.download_chat_filter
            ))

    def __filter_prompt(self, downloader, chat_id):
        start_time, end_time = self.__get_update_time(downloader, chat_id)
        topic: dict = downloader.download_chat_filter[chat_id].get('topic', {})
        topic_prompt: str = format_limited_text(
            sorted((topic_key.split('(')[0] for topic_key, status in topic.items() if status), key=int)
            if topic else [], unit=_('topic(s)')
        )
        topic_line: str = _('\n🗂️Included topics: {topic_prompt}').format(
            topic_prompt=topic_prompt
        ) if topic_prompt else ''
        keyword_config = downloader.download_chat_filter[chat_id]['keyword']
        scope_line = ''
        if keyword_config.keyword:
            scope = ','.join([
                _('Caption included in matching') if keyword_config.match_caption else _(
                    'Caption not included in matching'),
                _('File name included in matching') if keyword_config.match_file_name else _(
                    'File name not included in matching'),
                _('Case sensitive') if keyword_config.case_sensitive else _('Case insensitive')
            ])
            scope_line = _('\n🔐Current keyword matching conditions: {scope}').format(scope=scope)
        return (
            _('💬Download channel:`{chat_id}`\n⏮️Current start date:{start_time}\n⏭️Current end date:{end_time}\n📝Current download types:{dtype}\n🔑Current matching keyword:{keyword}{scope_line}\n👥Include comments:{comment_status}{topic_line}').format(
                chat_id=chat_id,
                start_time=start_time,
                end_time=end_time,
                dtype=self.__get_format_dtype(downloader, chat_id),
                keyword=self.__get_format_keywords(downloader, chat_id),
                scope_line=scope_line,
                comment_status=self.__get_format_comment_status(downloader, chat_id),
                topic_line=topic_line
            )
        )

    @staticmethod
    async def __verification_time(query, start_time, end_time) -> bool:
        if isinstance(start_time, datetime.datetime) and isinstance(end_time, datetime.datetime):
            if start_time > end_time:
                await query.message.reply_text(
                    text=_('❌Date setting failed\n`start date ({start_time})` > '
                           '`end date ({end_time})`\n').format(
                        start_time=start_time, end_time=end_time)
                )
                return False
            elif start_time == end_time:
                await query.message.reply_text(
                    text=_('❌Date setting failed\n`start date ({start_time})` = '
                           '`end date ({end_time})`\n').format(
                        start_time=start_time, end_time=end_time)
                )
                return False
        return True

    @staticmethod
    def __toggle_download_chat_dtype(downloader, chat_id, param):
        dtype_filter = downloader.download_chat_filter[chat_id]['download_type']
        status = getattr(dtype_filter, param)
        if sum(1 for dtype in DownloadType() if getattr(dtype_filter, dtype)) == 1 and status:
            raise ValueError
        setattr(dtype_filter, param, not status)
        f_s = _('Disable') if status else _('Enable')
        f_p = _('Set "{param}" type {status} for the /download_chat command.').format(status=f_s, param=param)
        log.info(_('{prefix}Current /download_chat download type settings: "{dtype}".').format(prefix=f_p,
                                                                                               dtype=dtype_filter))


class CommandButtonHandler(CallbackHandler):
    exact = (
        BotCallbackText.COMMAND_DOWNLOAD,
        BotCallbackText.COMMAND_UPLOAD,
        BotCallbackText.COMMAND_UPLOAD_R,
        BotCallbackText.COMMAND_DOWNLOAD_CHAT,
        BotCallbackText.COMMAND_FORWARD,
        BotCallbackText.LISTEN_DOWNLOAD_BTN,
        BotCallbackText.LISTEN_FORWARD_BTN
    )

    async def handle(self, ctx: CallbackContext) -> None:
        downloader = ctx.downloader
        query = ctx.query
        data = ctx.data
        command_map = {
            BotCallbackText.COMMAND_DOWNLOAD: BotCommandText.DOWNLOAD[0],
            BotCallbackText.COMMAND_DOWNLOAD_CHAT: BotCommandText.DOWNLOAD_CHAT[0],
            BotCallbackText.COMMAND_UPLOAD: BotCommandText.UPLOAD[0],
            BotCallbackText.COMMAND_UPLOAD_R: BotCommandText.UPLOAD_R[0],
            BotCallbackText.COMMAND_FORWARD: BotCommandText.FORWARD[0],
            BotCallbackText.LISTEN_DOWNLOAD_BTN: BotCommandText.LISTEN_DOWNLOAD[0],
            BotCallbackText.LISTEN_FORWARD_BTN: BotCommandText.LISTEN_FORWARD[0]
        }
        command = command_map.get(data)
        if not command:
            return None
        # 复用start_command_guide,与直接发送无参命令进入引导的行为保持一致。
        await downloader.start_command_guide(message=query.message, command=command, callback_query=query)


class MenuButtonHandler(CallbackHandler):
    exact = (
        BotCallbackText.MENU_DOWNLOAD,
        BotCallbackText.MENU_LISTEN,
        BotCallbackText.MENU_UPLOAD,
        BotCallbackText.MENU_AUTH,
        BotCallbackText.MENU_BACK
    )

    async def handle(self, ctx: CallbackContext) -> None:
        downloader = ctx.downloader
        query = ctx.query
        data = ctx.data
        if data == BotCallbackText.MENU_DOWNLOAD:
            try:
                await query.edit_message_text(
                    rich_message=pyrogram.types.InputRichMessage(
                        blocks=[
                            pyrogram.types.InputRichBlockSectionHeading(
                                text=_(BotButton.DOWNLOAD_MENU_TITLE),
                                size=2
                            ),
                            *downloader.menu_keyboard('download')
                        ],
                        skip_entity_detection=True
                    )
                )
            except MessageNotModified:
                pass
            return None
        elif data == BotCallbackText.MENU_LISTEN:
            try:
                await query.edit_message_text(
                    rich_message=pyrogram.types.InputRichMessage(
                        blocks=[
                            pyrogram.types.InputRichBlockSectionHeading(
                                text=_(BotButton.LISTEN_MENU_TITLE),
                                size=2
                            ),
                            *downloader.menu_keyboard('listen')
                        ],
                        skip_entity_detection=True
                    )
                )
            except MessageNotModified:
                pass
            return None
        elif data == BotCallbackText.MENU_UPLOAD:
            try:
                await query.edit_message_text(
                    rich_message=pyrogram.types.InputRichMessage(
                        blocks=[
                            pyrogram.types.InputRichBlockSectionHeading(
                                text=_(BotButton.UPLOAD_MENU_TITLE),
                                size=2
                            ),
                            *downloader.menu_keyboard('upload')
                        ],
                        skip_entity_detection=True
                    )
                )
            except MessageNotModified:
                pass
            return None
        elif data == BotCallbackText.MENU_AUTH:
            await downloader.show_auth_menu(
                client=downloader.bot,
                message=query.message,
                edit_message=query.message
            )
            return None
        elif data == BotCallbackText.MENU_BACK:
            menu = await downloader.help(user_id=query.from_user.id)
            try:
                await query.edit_message_text(
                    rich_message=pyrogram.types.InputRichMessage(blocks=menu.get('blocks'))
                )
            except MessageNotModified:
                pass
            return None
        else:
            return None


CALLBACK_HANDLERS: tuple = (
    MenuButtonHandler(),
    NoticeHandler(),
    PayHandler(),
    BackHandler(),
    TaskAssignHandler(),
    ListenInfoHandler(),
    LookupAuthInfoHandler(),
    ViewAuthListHandler(),
    AddAuthHandler(),
    CancelAuthInputHandler(),
    ShutdownHandler(),
    SettingsHandler(),
    TableHandler(),
    UploadDownloadSettingHandler(),
    DownloadTypeHandler(),
    ForwardTypeHandler(),
    ListenRemoveHandler(),
    AuthUserHandler(),
    DownloadChatHandler(),
    CommandButtonHandler()
)


async def dispatch_callback_data(ctx: CallbackContext) -> None:
    """按注册表顺序分发回调,首个匹配的处理器负责处理。"""
    for handler in CALLBACK_HANDLERS:
        if handler.match(ctx.data):
            await handler.handle(ctx)
            return None
