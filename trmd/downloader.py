# coding=UTF-8
# Author:Gentlesprite
# Software:PyCharm
# Time:2023-10-03 01:00:03
# File:downloader.py
import os
import sys
import asyncio

from functools import partial
from contextlib import aclosing
from sqlite3 import (
    OperationalError,
    ProgrammingError
)
from typing import (
    Set,
    Dict,
    Union,
    Callable,
    Optional
)

import pyrogram

from pyrogram.handlers import MessageHandler
from pyrogram.types.messages_and_media import ReplyParameters
from pyrogram.errors.exceptions.forbidden_403 import ChatWriteForbidden
from pyrogram.errors import (
    FloodWait,
    FloodPremiumWait,
    AuthBytesInvalid,
    BadMsgNotification,
    FileReferenceExpired
)
from pyrogram.errors.exceptions.bad_request_400 import (
    MsgIdInvalid,
    PeerIdInvalid,
    ChannelInvalid,
    UsernameInvalid,
    BotMethodInvalid,
    MessageNotModified,
    UsernameNotOccupied,
    ChannelPrivate as ChannelPrivate_400,
    ChatForwardsRestricted as ChatForwardsRestricted_400
)
from pyrogram.errors.exceptions.not_acceptable_406 import (
    ChannelPrivate as ChannelPrivate_406,
    ChatForwardsRestricted as ChatForwardsRestricted_406
)
from pyrogram.errors.exceptions.unauthorized_401 import (
    Unauthorized,
    SessionExpired,
    SessionRevoked,
    AuthKeyUnregistered
)
from trmd import (
    log,
    console,
    FORWARD_LIMIT,
    REQUIRE_KURIGRAM_VERSION
)
from trmd.web import Web
from trmd.remote import rc
from trmd.language import _
from trmd.filter import Filter
from trmd.app import Application
from trmd.notice import NoticeHub
from trmd.parser import PARSE_ARGS
from trmd.uploader import TRMDUploader
from trmd.client import TRMDClient
from trmd.task import (
    DownloadTask,
    UploadTask
)
from trmd.stdio import (
    MetaData,
    ProgressBar,
    Base64Image,
    ConnectionStatus
)
from trmd.bot import (
    Bot,
    CallbackData,
    KeyboardButton,
    CallbackContext,
    dispatch_callback_data
)
from trmd.storage import (
    StorageType,
    TRMDStorage,
    StorageDatabase,
    build_storage_database
)
from trmd.enums import (
    Emoji,
    Issues,
    LinkType,
    BotButton,
    BotMessage,
    NoticeType,
    DownloadType,
    DownloadStatus,
    KeywordFilter,
    DateRangeFilter,
    DownloadTypeFilter,
    BotCallbackText,
    SaveDirectoryPrefix
)
from trmd.path_tool import (
    split_path,
    safe_delete,
    safe_replace,
    get_file_size,
    validate_title,
    compare_file_size,
    is_file_duplicate,
    move_to_save_directory
)
from trmd.utils import (
    ChatInfo,
    LimitCall,
    ListenTopicFilter,
    ctrl_c,
    get_my_id,
    rich_text,
    parse_link,
    flip_emoji,
    js_referral,
    check_bot_session,
    safe_length,
    safe_message,
    parse_chat_id,
    normalize_msgid,
    format_chat_link,
    check_environment,
    get_message_dtype,
    extract_message_text,
    collect_message_id,
    safe_delete_message,
    get_message_by_link,
    get_executable_path,
    get_chat_with_notify,
    save_message_entities,
    check_kurigram_version,
    truncate_display_filename,
    is_production_environment,
    extract_topic_id_from_link,
    extract_topic_id_from_message,
)


class TRMDDownloader(Bot):

    def __init__(self):
        super().__init__()
        # v2.2.1 修复Python 3.14起get_event_loop不再隐式创建导致抛出RuntimeError的问题。
        self.loop: asyncio.AbstractEventLoop = asyncio.new_event_loop()
        asyncio.set_event_loop(self.loop)
        self.event: asyncio.Event = asyncio.Event()
        self.pause_event: asyncio.Event = asyncio.Event()  # 全局暂停事件,暂停时clear,恢复时set。
        self.queue: asyncio.Queue = asyncio.Queue()
        self.scheduler: Union[asyncio.Task, None] = None  # 下载调度器。
        self.pending_retry_tasks: Set[asyncio.Task] = set()  # 待执行的重试任务,避免主循环在重试重新入队前提前退出。
        self.app: Application = Application()
        self.is_running: bool = False
        self.running_log: Set[bool] = set()
        self.running_log.add(self.is_running)
        self.pb: ProgressBar = ProgressBar()
        self.uploader: Union[TRMDUploader, None] = None
        self.cd: Union[CallbackData, None] = None
        self.forward_limit_call: Union[LimitCall, None] = None  # 转发频率限制器,避免转发过快触发风控。
        self.web_remove_listen: set = set()  # 网页面板发起的移除监听命令,机器人识别后直接移除,不再发送二次确认按钮。
        self.media_group_ids_cache: dict = {}  # 媒体组成员id列表缓存,键为 media_group_id,避免同组多条消息重复调用get_media_group()。
        self.my_id: int = 0
        # 复用配置向导已启动的Web实例,保证全程只有一个服务与端口;未经过向导时才新建。
        self.web: Web = getattr(self.app.user_config, 'config_web', None) or Web(self)
        self.storage_database: Union[StorageDatabase, None] = None  # 网页存储数据库,保存下载与上传存储。
        self.pending_storage_tasks: Set[asyncio.Task] = set()  # 待落库的存储任务,退出前统一等待,避免丢失最后的存储。
        self.chat_progress_trackers: Set[asyncio.Task] = set()  # /download_chat后台进度跟踪协程,事件循环对task仅持弱引用,显式保存防中途回收。

    def env_save_directory(
            self,
            message: pyrogram.types.Message
    ) -> str:
        save_directory = self.app.user_config.save_directory
        for placeholder in SaveDirectoryPrefix():
            if placeholder in save_directory:
                if placeholder == SaveDirectoryPrefix.CHAT_ID:
                    save_directory = save_directory.replace(
                        placeholder,
                        str(getattr(getattr(message, 'chat'), 'id', 'UNKNOWN_CHAT_ID'))
                    )
                if placeholder == SaveDirectoryPrefix.CHAT_NAME:
                    save_directory = save_directory.replace(
                        placeholder,
                        validate_title(str(getattr(getattr(message, 'chat'), 'full_name', 'UNKNOWN_CHAT_NAME')))
                    )
                if placeholder == SaveDirectoryPrefix.MIME_TYPE:
                    dtype: str = get_message_dtype(message, self.app.user_config.download_type)
                    if dtype:
                        save_directory = save_directory.replace(placeholder, dtype)
                if placeholder in (SaveDirectoryPrefix.MESSAGE_ID, SaveDirectoryPrefix.MESSAGE_ID_WITH_ENTITIES):
                    media_group_id = getattr(message, 'media_group_id', None)
                    if media_group_id:
                        group_ids = self.media_group_ids_cache.get(media_group_id)
                        group_range = f'{min(group_ids)}-{max(group_ids)}' if group_ids else None
                        save_directory = save_directory.replace(
                            placeholder, group_range if group_range else str(media_group_id))
                    else:
                        save_directory = save_directory.replace(
                            placeholder,
                            str(getattr(message, 'id', 'UNKNOWN_MESSAGE_ID'))
                        )
        return save_directory

    def add_web_storage(self, storage: TRMDStorage) -> None:
        """登记网页下载/上传存储。

        存储属于辅助操作:投递落库任务时出错只记日志,绝不影响下载与上传主流程。
        """

        if self.storage_database is None:
            return
        try:
            task = asyncio.create_task(self.storage_database.add_storage(storage))
            self.pending_storage_tasks.add(task)
            task.add_done_callback(self.pending_storage_tasks.discard)
        except Exception as e:
            log.warning(_('Failed to register web storage due to "{error}"').format(error=e))

    def storage_download(
            self,
            message: pyrogram.types.Message,
            link: str,
            file_name: str,
            file_size: int,
            status: str,
            error_msg: str = ''
    ) -> None:
        """登记下载记录,文件路径取下载完成后的最终保存路径。"""

        if self.storage_database is None:
            return
        chat = getattr(message, 'chat', None)
        chat_id = parse_chat_id(link, getattr(chat, 'id', None))
        self.add_web_storage(
            TRMDStorage(
                storage_type=StorageType.DOWNLOAD,
                chat_id=chat_id,
                chat_name=ChatInfo.get(chat_id) or str(
                    getattr(chat, 'title', '') or getattr(chat, 'first_name', '') or ''),
                message_id=getattr(message, 'id', None),
                file_name=file_name,
                file_path=os.path.join(self.env_save_directory(message), file_name),
                file_size=file_size,
                file_type=get_message_dtype(message, self.app.user_config.download_type) or '',
                status=status,
                error_msg=error_msg,
                link=str(link)
            )
        )

    async def get_download_link_from_bot(
            self,
            client: pyrogram.Client,
            message: pyrogram.types.Message,
            with_upload: Union[dict, None] = None,
            owner: Union[int, None] = None
    ):
        link_meta: Union[dict, None] = await super().get_download_link_from_bot(
            client=client,
            message=message,
            with_upload=with_upload,
            owner=owner
        )
        if link_meta is None:
            return None
        right_link: set = link_meta.get('right_link')
        invalid_link: set = link_meta.get('invalid_link')
        last_bot_message: Union[pyrogram.types.Message, None] = link_meta.get('last_bot_message')
        link_count: int = len(right_link) + len(invalid_link)
        if last_bot_message and link_count <= Bot.MAX_BOT_NOTICE_ITEMS:  # 消息条数超过设定值时通知文案过长,编辑频繁易触发风控,此时不再通知。
            await self.safe_edit_message(
                client=client,
                message=message,
                last_message_id=last_bot_message.id,
                text=self.update_text(
                    right_link=right_link,
                    invalid_link=invalid_link
                )
            )
        elif not with_upload and link_count > Bot.MAX_BOT_NOTICE_ITEMS:  # 仅当非下载后上传且链接确实过多时才告警;下载后上传静默由上传结果统一反馈,不算异常。
            log.info(_('Message too long, task notification cannot be shown via bot.'))
        links: Union[set, None] = self.__process_links(link=list(right_link))

        if links is None:
            return None
        # 记录任务创建者:下载完成通知与「下载后上传」的后续通知都回到发令者。
        # 优先使用显式传入的owner(受限「下载后上传」场景),否则回退到消息发送者。
        requester = owner if owner is not None else message.from_user.id
        # 登记创建者显示名,网页面板的「通知」板块据此展示"谁创建的任务"。
        NoticeHub.add_owner(owner=requester, user=message.from_user)
        for link in links:
            # 预登记:覆盖"上一条已入队、下一条尚未开始解析"的循环间隙,入队后由create_download_task移除。
            DownloadTask.PENDING_ENQUEUE.add(link)
            task: dict = await self.create_download_task(
                message_ids=link,
                retry=None,
                with_upload=with_upload,
                owner=requester
            )
            dl_task = DownloadTask.get(link)
            # 同一链接可能被不同用户先后下载,任务对象在TASKS中长期缓存,
            # 必须每次请求都刷新归属者,否则会沿用首个用户导致完成通知发错人。
            if dl_task is not None:
                dl_task.owner = requester
            if isinstance(with_upload, dict) and with_upload.get('owner') is None:
                with_upload['owner'] = requester
            invalid_link.add(link) if task.get('status') == DownloadStatus.FAILURE else self.bot_task_link.add(link)
        right_link -= invalid_link
        if last_bot_message and link_count <= Bot.MAX_BOT_NOTICE_ITEMS:
            await self.safe_edit_message(
                client=client,
                message=message,
                last_message_id=last_bot_message.id,
                text=self.update_text(
                    right_link=right_link,
                    invalid_link=invalid_link
                )
            )

    async def get_upload_link_from_bot(
            self,
            client: pyrogram.Client,
            message: pyrogram.types.Message,
            delete: bool = False,
            save_directory: str = None,
            recursion: bool = False,
            valid_link_cache: dict = None
    ):
        link_meta: Union[dict, None] = await super().get_upload_link_from_bot(
            client=client,
            message=message,
            delete=delete,
            save_directory=save_directory,
            recursion=recursion,
            valid_link_cache=valid_link_cache
        )
        if link_meta is None:
            return None
        target_link: str = link_meta.get('target_link')
        valid_link_cache: dict = link_meta.get('valid_link_cache')
        upload_task = link_meta.get('upload_task')
        upload_task.with_delete = self.gc.upload_delete
        await self.uploader.create_upload_task(
            link=valid_link_cache.get(target_link, None) or target_link if valid_link_cache else target_link,
            upload_task=upload_task
        )

    @staticmethod
    async def send_pay_qr(
            client: pyrogram.Client,
            chat_id: Union[int, str]
    ) -> None:
        try:
            await client.send_rich_message(
                chat_id=chat_id,
                rich_message=pyrogram.types.InputRichMessage(
                    blocks=[
                        pyrogram.types.InputRichBlockSectionHeading(
                            text=_('💰Support author'),
                            size=1
                        ),
                        pyrogram.types.InputRichBlockList(items=[
                            pyrogram.types.InputRichBlockListItem(blocks=[
                                pyrogram.types.InputRichBlockParagraph(text=_('USDT TRC20:')),
                                pyrogram.types.InputRichBlockPreformatted(
                                    text=MetaData.USDT_TRC20,
                                    language='text'
                                )
                            ]),
                            pyrogram.types.InputRichBlockListItem(blocks=[
                                pyrogram.types.InputRichBlockParagraph(text=_('Alipay, WeChat:')),
                                pyrogram.types.InputRichBlockPhoto(
                                    photo=pyrogram.types.InputMediaPhoto(
                                        media=Base64Image.base64_to_binary_io(Base64Image.pay)
                                    )
                                )
                            ]),
                            pyrogram.types.InputRichBlockListItem(blocks=[
                                pyrogram.types.InputRichBlockParagraph(text=_('Afdian:')),
                                pyrogram.types.InputRichBlockParagraph(
                                    text=pyrogram.types.RichTextUrl(
                                        text=_('Click here'),
                                        url=MetaData.AFDIAN_URL
                                    )
                                )
                            ])
                        ]),
                        pyrogram.types.InputRichBlockFooter(
                            text=_('Your support keeps this project going.')
                        )
                    ]
                ),
                disable_notification=True
            )
        except Exception as e:
            log.info(_('Failed to send the support rich message due to "{error}"').format(error=e))

    async def start(
            self,
            client: pyrogram.Client,
            message: pyrogram.types.Message
    ):
        self.last_client: pyrogram.Client = client
        self.last_message: pyrogram.types.Message = message
        if getattr(PARSE_ARGS, 'test', False) and is_production_environment():
            return None
        if self.gc.config.get(BotCallbackText.NOTICE):
            chat_id = message.from_user.id
            await super().start(client, message)
            await self.send_pay_qr(client=client, chat_id=chat_id)

    async def callback_data(self, client: pyrogram.Client, callback_query: pyrogram.types.CallbackQuery):
        data = await super().callback_data(client, callback_query)
        if data is None:
            return None
        kb = KeyboardButton(callback_query)
        ctx = CallbackContext(downloader=self, client=client, query=callback_query, kb=kb, data=data)
        await dispatch_callback_data(ctx)

    async def forward(
            self,
            client: pyrogram.Client,
            message: pyrogram.types.Message,
            message_id: int,
            origin_chat_id: Union[str, int],
            target_chat_id: Union[str, int],
            target_link: str,
            download_upload: Optional[bool] = False,
            media_group: Optional[list] = None,
            owner: Union[int, None] = None
    ):
        try:
            if not self.check_type(message):
                console.log(
                    _('[Channel]:"{origin_chat_id}",[Message ID]:"{message_id}" ➡️ [Channel]:"{target_chat_id}",[Status]:Skip forward.').format(
                        origin_chat_id=origin_chat_id,
                        message_id=message_id,
                        target_chat_id=target_chat_id
                    )
                )
                await asyncio.create_task(
                    self.done_notice(
                        _('"{origin_chat_id}",[Message ID]:{message_id} ➡️ "{target_chat_id}",Skip forward(this type is filtered).').format(
                            origin_chat_id=origin_chat_id,
                            message_id=message_id,
                            target_chat_id=target_chat_id
                        ),
                        requester=owner,
                        notice_type=NoticeType.FORWARD
                    )
                )
                return None
            # 全局暂停时不进行转发,等待恢复后再继续。
            while self.app.is_paused:
                await self.pause_event.wait()
            # 限制每分钟的转发次数,避免转发过快触发风控。
            await self.forward_limit_call.wait() if isinstance(self.forward_limit_call, LimitCall) else None
            if media_group:
                while True:
                    try:
                        await self.app.client.copy_media_group(
                            chat_id=target_chat_id,
                            from_chat_id=origin_chat_id,
                            message_id=message_id,
                            disable_notification=True
                        )
                        break
                    except (FloodWait, FloodPremiumWait) as e:
                        amount = e.value
                        ConnectionStatus.enter_flood(
                            _('[{client_name}] Too many requests to forward messages, wait {seconds} seconds before continuing.').format(
                                client_name=self.app.client.name,
                                seconds=amount
                            )
                        )
                        await asyncio.sleep(amount)
                        ConnectionStatus.leave_flood()
            elif getattr(message, 'text', False):
                while True:
                    try:
                        await self.app.client.send_message(
                            chat_id=target_chat_id,
                            text=message.text,
                            entities=getattr(message, 'entities', None),
                            disable_notification=True,
                            protect_content=False
                        )
                        break
                    except (FloodWait, FloodPremiumWait) as e:
                        amount = e.value
                        ConnectionStatus.enter_flood(
                            _('[{client_name}] Too many requests to send messages, wait {seconds} seconds before continuing.').format(
                                client_name=self.app.client.name,
                                seconds=amount
                            )
                        )
                        await asyncio.sleep(amount)
                        ConnectionStatus.leave_flood()
                    except Exception as e:
                        log.error(_('Unable to forward the message "{text}" due to "{error}"').format(
                            text=message.text,
                            error=e
                        ))
                        break
            else:
                while True:
                    try:
                        await self.app.client.copy_message(
                            chat_id=target_chat_id,
                            from_chat_id=origin_chat_id,
                            message_id=message_id,
                            disable_notification=True,
                            protect_content=False
                        )
                        break
                    except (FloodWait, FloodPremiumWait) as e:
                        amount = e.value
                        ConnectionStatus.enter_flood(
                            _('[{client_name}] Too many requests to forward messages, wait {seconds} seconds before continuing.').format(
                                client_name=self.app.client.name,
                                seconds=amount
                            )
                        )
                        await asyncio.sleep(amount)
                        ConnectionStatus.leave_flood()
            p_message_id = _(', ').join(map(str, media_group)) if media_group else message_id
            console.log(
                _('[Channel]:"{origin_chat_id}",[Message ID]:"{message_id}" ➡️ [Channel]:"{target_chat_id}",[Status]:Forward success.').format(
                    origin_chat_id=origin_chat_id,
                    message_id=p_message_id,
                    target_chat_id=target_chat_id
                )
            )
            await asyncio.create_task(
                self.done_notice(
                    _('"{origin_chat_id}",[Message ID]:{message_id} ➡️ "{target_chat_id}",Forward success.').format(
                        origin_chat_id=origin_chat_id,
                        message_id=p_message_id,
                        target_chat_id=target_chat_id
                    ),
                    requester=owner,
                    notice_type=NoticeType.FORWARD
                )
            )
        except (ChatForwardsRestricted_400, ChatForwardsRestricted_406):
            if not download_upload:
                if (
                        getattr(getattr(message, 'chat', None), 'is_creator', False) or
                        getattr(getattr(message, 'chat', None), 'is_admin', False)
                ) and (
                        getattr(getattr(message, 'from_user', None), 'id', -1) ==
                        getattr(getattr(client, 'me', None), 'id', None)
                ):
                    return None
                raise
            link = message.link
            if not self.gc.download_upload:
                await self.bot.send_rich_message(
                    # 谁创建的转发任务就通知谁;未记录创建者时回退到登录账号自己。
                    chat_id=owner if owner is not None else client.me.id,
                    reply_parameters=ReplyParameters(message_id=message_id),
                    rich_message=pyrogram.types.InputRichMessage(
                        blocks=[
                            pyrogram.types.InputRichBlockParagraph(
                                text=rich_text(
                                    _(
                                        '⚠️Unable to forward\n`{link}`\nContent protection restriction (you can set download-then-upload on restricted forwarding in [Settings] -> [Upload Settings]).').format(
                                        link=link
                                    )
                                )
                            ),
                            pyrogram.types.InputRichBlockButtons(buttons=[
                                pyrogram.types.RichMessageButton(
                                    BotButton.SETTING,
                                    callback_data=BotCallbackText.SETTING,
                                    style=pyrogram.enums.ButtonStyle.PRIMARY
                                )
                            ])
                        ],
                        skip_entity_detection=True
                    )
                )
                return None
            original_text = self.last_message.text
            try:
                self.last_message.text = f'/download {link}?single'
                await self.get_download_link_from_bot(
                    client=self.last_client,
                    message=self.last_message,
                    with_upload={
                        'link': target_link,
                        'file_name': None,
                        'with_delete': self.gc.upload_delete,
                        'send_as_media_group': True,
                        'owner': owner
                    },
                    owner=owner
                )
            finally:
                self.last_message.text = original_text
            p = _('「📥📤Download and upload task」[Channel]:"{chat_id}",[Link]:"{link}".').format(
                chat_id=target_chat_id, link=link)
            console.log(p, style='#FF4689')
            log.info(p)

    async def forward_media_group(
            self,
            client: pyrogram.Client,
            group_messages: list,
            origin_chat_id: Union[str, int],
            target_chat_id: Union[str, int],
            target_link: str,
            storage_id: list,
            owner: Union[int, None] = None
    ):
        """结算媒体组,组内混合了被过滤的类型时退化为逐条转发,避免整体转发绕过过滤设置。"""
        group_ids = sorted(m.id for m in group_messages)
        passed = [m for m in group_messages if self.check_type(m)]
        if passed and len(passed) != len(group_messages):
            # 组内混合了被过滤的类型,退化为逐条转发,由forward内的check_type决定转发或跳过。
            for m in group_messages:
                await self.forward(
                    client=client,
                    message=m,
                    message_id=m.id,
                    origin_chat_id=origin_chat_id,
                    target_chat_id=target_chat_id,
                    target_link=target_link,
                    owner=owner
                )
                storage_id.append(m.id)
            return None
        await self.forward(
            client=client,
            message=group_messages[0],
            message_id=group_ids[0],
            origin_chat_id=origin_chat_id,
            target_chat_id=target_chat_id,
            target_link=target_link,
            media_group=group_ids,
            owner=owner
        )
        storage_id.extend(group_ids)

    async def get_forward_link_from_bot(
            self, client: pyrogram.Client,
            message: pyrogram.types.Message
    ) -> Union[dict, None]:
        meta: Union[dict, None] = await super().get_forward_link_from_bot(client, message)
        if meta is None:
            return None
        self.last_client: pyrogram.Client = client
        self.last_message: pyrogram.types.Message = message
        # 谁发起的转发就归属给谁,后续通知与「受限→下载后上传」的反馈都回到此人。
        owner: Union[int, None] = message.from_user.id
        # 登记创建者显示名,网页面板的「通知」板块据此展示"谁创建的任务"。
        NoticeHub.add_owner(owner=owner, user=message.from_user)
        origin_link: str = meta.get('origin_link')
        target_link: str = meta.get('target_link')
        start_id: int = meta.get('message_range')[0]
        end_id: int = meta.get('message_range')[1]
        last_message: Union[pyrogram.types.Message, None] = None
        loading = _('🚛Forwarding messages, please wait...')
        try:
            origin_meta: Union[dict, None] = await parse_link(
                client=self.app.client,
                link=origin_link
            )
            target_meta: Union[dict, None] = await parse_link(
                client=self.app.client,
                link=target_link
            )
            if not all([origin_meta, target_meta]):
                raise Exception(_('Invalid origin_link or target_link'))
            origin_chat_id = origin_meta.get('chat_id')
            target_chat_id = target_meta.get('chat_id')
            origin_chat: Union[pyrogram.types.Chat, None] = await get_chat_with_notify(
                user_client=self.app.client,
                bot_client=client,
                bot_message=message,
                chat_id=origin_chat_id,
                error_msg=_('⬇️Source channel does not exist\n{origin_link}').format(origin_link=origin_link)
            )
            target_chat: Union[pyrogram.types.Chat, None] = await get_chat_with_notify(
                user_client=self.app.client,
                bot_client=client,
                bot_message=message,
                chat_id=target_chat_id,
                error_msg=_('⬇️Target channel does not exist\n{target_link}').format(target_link=target_link)
            )
            if not all([origin_chat, target_chat]):
                return None
            my_id = await get_my_id(client)
            if target_chat.id == my_id:
                await client.send_message(
                    chat_id=message.from_user.id,
                    text=_('⚠️Cannot forward to this bot'),
                    reply_parameters=ReplyParameters(message_id=message.id)
                )
                return None
            storage_id: list = []
            last_message = await client.send_message(
                chat_id=message.from_user.id,
                reply_parameters=ReplyParameters(message_id=message.id),
                link_preview_options=Bot.LINK_PREVIEW_OPTIONS,
                text=loading
            )
            # 媒体组在源频道中连续返回,按 media_group_id(raw层grouped_id)本地分组,即可零RPC拿到整组消息ID,待组结束再整体转发并合并为一条日志。
            pending_group_id = None
            pending_messages: list = []
            async for i in self.app.client.get_chat_history(
                    chat_id=origin_chat.id,
                    offset_id=start_id,
                    max_id=end_id,
                    reverse=True
            ):
                try:
                    message_id = i.id
                    media_group_id = getattr(i, 'media_group_id', None)
                    if media_group_id is not None:
                        # 同组消息连续到达,先收集整组ID,组结束后再整体转发。
                        if pending_group_id is None:
                            pending_group_id = media_group_id
                            pending_messages = [i]
                        elif media_group_id == pending_group_id:
                            pending_messages.append(i)
                        else:
                            # 理论上媒体组连续不会出现新组,保险起见先结算旧组。
                            group_messages = pending_messages
                            pending_group_id = media_group_id
                            pending_messages = [i]
                            await self.forward_media_group(
                                client=client,
                                group_messages=group_messages,
                                origin_chat_id=origin_chat_id,
                                target_chat_id=target_chat_id,
                                target_link=target_link,
                                storage_id=storage_id,
                                owner=owner
                            )
                        continue
                    # 非媒体组消息,若前面有未结算的媒体组,先结算该媒体组。
                    if pending_group_id is not None:
                        group_messages = pending_messages
                        pending_group_id = None
                        pending_messages = []
                        await self.forward_media_group(
                            client=client,
                            group_messages=group_messages,
                            origin_chat_id=origin_chat_id,
                            target_chat_id=target_chat_id,
                            target_link=target_link,
                            storage_id=storage_id,
                            owner=owner
                        )
                    await self.forward(
                        client=client,
                        message=i,
                        message_id=message_id,
                        origin_chat_id=origin_chat_id,
                        target_chat_id=target_chat_id,
                        target_link=target_link,
                        owner=owner
                    )
                    storage_id.append(message_id)
                except (ChatForwardsRestricted_400, ChatForwardsRestricted_406):
                    channel = '@' + origin_chat.username if isinstance(
                        getattr(origin_chat, 'username'),
                        str) else ''
                    if not self.gc.download_upload:
                        bot_message = await client.send_rich_message(
                            chat_id=message.from_user.id,
                            reply_parameters=ReplyParameters(message_id=message.id),
                            rich_message=pyrogram.types.InputRichMessage(
                                blocks=[
                                    pyrogram.types.InputRichBlockParagraph(
                                        text=rich_text(_(
                                            '⚠️Cannot forward\n`{origin_link}`\n{channel} has content protection restrictions.').format(
                                            origin_link=origin_link,
                                            channel=channel
                                        )
                                        )
                                    ),
                                    *KeyboardButton.restrict_forward_button()
                                ],
                                skip_entity_detection=True
                            )
                        )
                        self.cd.set(bot_message.id, {
                            'origin_link': origin_link,
                            'target_link': target_link,
                            'start_id': start_id,
                            'end_id': end_id
                        })
                        return None
                    original_text = self.last_message.text
                    try:
                        self.last_message.text = f'/download {origin_link} {start_id} {end_id}'
                        await self.get_download_link_from_bot(
                            client=self.last_client,
                            message=self.last_message,
                            with_upload={
                                'link': target_link,
                                'file_name': None,
                                'with_delete': self.gc.upload_delete,
                                'send_as_media_group': True,
                                'owner': owner
                            },
                            owner=owner
                        )
                    finally:
                        self.last_message.text = original_text
                    # 内容保护:回退至下载后上传,把 loading 提示就地改为回退通知,避免静默删除且无反馈。
                    last_message = await self.safe_edit_message(
                        client=client, message=message,
                        last_message_id=last_message.id,
                        text=(
                            _('⚠️`{origin_link}`\n{channel} has content protection restrictions; forwarding has fallen back to download-then-upload\n(Messages sent via `/forward` with download-then-upload cannot be filtered by `[Forward settings]`)').format(
                                origin_link=origin_link,
                                channel=channel
                            )
                        ),
                    )
                    break
                except Exception as e:
                    log.warning(
                        _('[Channel]:"{origin_chat_id}",[Message ID]:"{message_id}" ➡️ [Channel]:"{target_chat_id}",[Status]:Forward failure,[Reason]:"{error}".').format(
                            origin_chat_id=origin_chat_id,
                            message_id=i.id,
                            target_chat_id=target_chat_id,
                            error=e
                        ))
                    await asyncio.create_task(
                        self.done_notice(
                            _('"{origin_chat_id}",[Message ID]:{message_id} ➡️ "{target_chat_id}",Forward failure。\n(see the terminal for details)').format(
                                origin_chat_id=origin_chat_id,
                                message_id=i.id,
                                target_chat_id=target_chat_id
                            ),
                            requester=owner,
                            notice_type=NoticeType.FORWARD
                        )
                    )
            else:
                if pending_group_id is not None:
                    # 循环正常结束时,结算末尾尚未转发的媒体组。
                    group_messages = pending_messages
                    try:
                        await self.forward_media_group(
                            client=client,
                            group_messages=group_messages,
                            origin_chat_id=origin_chat_id,
                            target_chat_id=target_chat_id,
                            target_link=target_link,
                            storage_id=storage_id,
                            owner=owner
                        )
                    except (ChatForwardsRestricted_400, ChatForwardsRestricted_406):
                        # 末尾媒体组转发受限,与循环内保持一致转为整段下载后上传。
                        channel = '@' + origin_chat.username if isinstance(
                            getattr(origin_chat, 'username'), str) else ''
                        if not self.gc.download_upload:
                            bot_message = await client.send_rich_message(
                                chat_id=message.from_user.id,
                                reply_parameters=ReplyParameters(message_id=message.id),
                                rich_message=pyrogram.types.InputRichMessage(
                                    blocks=[
                                        pyrogram.types.InputRichBlockParagraph(
                                            text=rich_text(_(
                                                '⚠️Cannot forward\n`{origin_link}`\n{channel} has content protection restrictions.').format(
                                                origin_link=origin_link,
                                                channel=channel
                                            )
                                            )
                                        ),
                                        *KeyboardButton.restrict_forward_button()
                                    ],
                                    skip_entity_detection=True
                                )
                            )
                            self.cd.set(bot_message.id, {
                                'origin_link': origin_link,
                                'target_link': target_link,
                                'start_id': start_id,
                                'end_id': end_id
                            })
                            return None
                        self.last_message.text = f'/download {origin_link} {start_id} {end_id}'
                        await self.get_download_link_from_bot(
                            client=self.last_client,
                            message=self.last_message,
                            with_upload={
                                'link': target_link,
                                'file_name': None,
                                'with_delete': self.gc.upload_delete,
                                'send_as_media_group': True
                            }
                        )
                        # 内容保护:回退至下载后上传,把 loading 提示就地改为回退通知,避免静默删除且无反馈。
                        last_message = await self.safe_edit_message(
                            client=client, message=message,
                            last_message_id=last_message.id,
                            text=(
                                _('`{link}`\n⚠️{channel} has content protection restriction, the forward task has fallen back to download-then-upload\n(Messages sent via the `/forward` command as download-then-upload cannot be filtered by `[forward settings]`)').format(
                                    link=origin_link,
                                    channel=channel
                                )
                            ),
                        )
                        return None
                if not storage_id:
                    last_message = await self.safe_edit_message(
                        client=client,
                        message=message,
                        last_message_id=last_message.id,
                        text=safe_message(_('🌫️No valid messages found'))
                    )
                    return None
                invalid_id: list = []
                for i in range(start_id, end_id + 1):
                    if i not in storage_id:
                        invalid_id.append(i)
                if invalid_id:
                    if len(invalid_id) > Bot.MAX_BOT_NOTICE_ITEMS:
                        # 缺失过多时逐条列出会反复编辑甚至重发消息,极易触发风控,改为只提示跳过条数。
                        last_message = await self.safe_edit_message(
                            client=client,
                            message=message,
                            last_message_id=last_message.id,
                            text=safe_message(BotMessage.TOO_MANY_INVALID_FORWARD_MESSAGE.format(count=len(invalid_id)))
                        )
                    else:
                        last_message = await self.safe_edit_message(
                            client=client,
                            message=message,
                            last_message_id=last_message.id,
                            text=safe_message(BotMessage.INVALID)
                        )
                        invalid_chat = await format_chat_link(
                            link=origin_link,
                            client=self.app.client,
                            topic=origin_chat.is_forum
                        )
                        invalid_chat = invalid_chat if invalid_chat else 'Your Saved Messages'
                        invalid_text = '\n'.join(f'{invalid_chat}/{i}' for i in invalid_id)
                        await safe_delete_message(last_message) if len(invalid_text) >= 3969 else None
                        last_message = await self.safe_edit_message(
                            client=client,
                            message=message,
                            last_message_id=last_message.id,
                            text=safe_message(f'{last_message.text}\n{invalid_text}'),
                            entities=last_message.entities
                        )
                direct_url: str = await format_chat_link(
                    link=target_link,
                    client=self.app.client,
                    topic=target_chat.is_forum
                )
                last_message = await self.safe_edit_message(
                    client=client,
                    message=message,
                    last_message_id=last_message.id,
                    text=safe_message(
                        _('{text}\n🌟 Forward task completed\n(If a forwarding filter rule is set, see the terminal for forwarding records, not shown here)').format(
                            text=last_message.text.strip(loading)
                        )),
                    button_blocks=[
                        pyrogram.types.InputRichBlockButtons(buttons=[
                            pyrogram.types.RichMessageButton(
                                BotButton.CLICK_VIEW,
                                url=direct_url
                            )
                        ])
                    ] if direct_url else None
                )
        except AttributeError as e:
            log.exception(_('Error while forwarding due to "{error}"').format(error=e))
            await client.send_message(
                chat_id=message.from_user.id,
                reply_parameters=ReplyParameters(message_id=message.id),
                text=_('⬇️Error\n(See the terminal for details)')
            )
        except (ValueError, KeyError, UsernameInvalid, ChatWriteForbidden):
            msg: str = ''
            if any('/c' in link for link in (origin_link, target_link)):
                msg = _(
                    '(For private or topic channels, the current account must join the source channel, and the target channel must allow uploads)')
            await client.send_message(
                chat_id=message.from_user.id,
                reply_parameters=ReplyParameters(message_id=message.id),
                text=_('❌No valid link found.\n') + msg
            )
        except Exception as e:
            log.exception(_('Error while forwarding due to "{error}"').format(error=e))
            await client.send_message(
                chat_id=message.from_user.id,
                reply_parameters=ReplyParameters(message_id=message.id),
                text=_('⬇️Error\n(See the terminal for details)')
            )
        finally:
            if last_message and getattr(last_message, 'text', '') == loading:
                await safe_delete_message(last_message)

    async def cancel_listen(
            self,
            client: pyrogram.Client,
            message: pyrogram.types.Message,
            link: str,
            command: str,
            from_web: bool = False
    ):
        args: list = link.split()
        forward_emoji = ' ➡️ '
        named_link: str = link if len(args) == 1 else forward_emoji.join(args)
        if from_web:  # 网页面板发起的移除,直接删除监听,不再发送二次确认按钮。
            if command == '/listen_download':
                self.app.client.remove_handler(self.listen_download_chat.get(link))
                self.listen_download_chat.pop(link, None)
                p: str = _('Listen-and-download removed, channel link: "{link}".').format(link=link)
                log.info(_('{prefix}Current listen download info: "{info}".').format(
                    prefix=p, info=list(self.listen_download_chat)))
            else:
                self.app.client.remove_handler(self.listen_forward_chat.get(link))
                self.listen_forward_chat.pop(link, None)
                rule: str = ' -> '.join(args)
                p: str = _('Listen-and-forward removed, forward rule: "{rule}".').format(rule=rule)
                log.info(_('{prefix}Current listen-and-forward info: "{info}".').format(
                    prefix=p,
                    info=list(self.listen_forward_chat)
                ))
            console.log(p, style='#FF4689')
            await client.send_rich_message(
                chat_id=message.from_user.id,
                reply_parameters=ReplyParameters(message_id=message.id),
                rich_message=pyrogram.types.InputRichMessage(
                    blocks=[
                        pyrogram.types.InputRichBlockParagraph(text=rich_text(f'{named_link}')),
                        pyrogram.types.InputRichBlockButtons(buttons=[
                            pyrogram.types.RichMessageButton(
                                BotButton.ALREADY_REMOVE,
                                callback_data=BotCallbackText.NULL
                            )
                        ])
                    ],
                    skip_entity_detection=True
                )
            )
            return None
        bot_message = await client.send_rich_message(
            chat_id=message.from_user.id,
            reply_parameters=ReplyParameters(message_id=message.id),
            rich_message=pyrogram.types.InputRichMessage(
                blocks=[
                    pyrogram.types.InputRichBlockParagraph(text=rich_text(_(
                        '`{named_link}`\n🚛Already in the listening list.'
                    ).format(named_link=named_link))),
                    pyrogram.types.InputRichBlockButtons(buttons=[
                        pyrogram.types.RichMessageButton(
                            BotButton.DROP,
                            callback_data=f'{BotCallbackText.REMOVE_LISTEN_DOWNLOAD} {link}' if command == '/listen_download' else BotCallbackText.REMOVE_LISTEN_FORWARD
                        )
                    ])
                ],
                skip_entity_detection=True
            )
        )
        if command == '/listen_forward':
            self.cd.set(bot_message.id, {
                'link': link
            })

    async def cancel_listen_from_web(
            self,
            kind: str,
            link: str
    ) -> dict:
        """按网页面板的请求移除已注册的监听下载或监听转发。

        网页面板没有内联按钮可点,因此复用机器人命令:让用户端向机器人发送与注册监听
        完全一致的命令,机器人检测到监听已存在时直接移除,不再发送二次确认按钮。

        Args:
            kind: 监听类型,`download`为监听下载,`forward`为监听转发。
            link: 监听下载为频道链接;监听转发为"监听频道 转发频道"。

        Returns:
            dict: status为是否移除成功,失败时e_code为失败原因。
        """
        if not link:
            return {'status': False, 'e_code': _('Missing link to remove.')}
        if not self.is_bot_running or self.bot is None:
            return {'status': False, 'e_code': _('The bot is not running; cannot remove the listener.')}
        if kind == 'download':
            if link not in self.listen_download_chat:
                return {'status': False, 'e_code': _('This listen-and-download does not exist.')}
            text: str = f'/listen_download {link}'
        elif kind == 'forward':
            if link not in self.listen_forward_chat:
                return {'status': False, 'e_code': _('This listen-and-forward does not exist.')}
            text: str = f'/listen_forward {link}'
        else:
            return {'status': False, 'e_code': _('Unknown listen type.')}
        self.web_remove_listen.add(text)  # 先登记,确保机器人处理该命令时能识别为网页面板发起的移除。
        result = await self.send_message_to_bot(text=text)
        if isinstance(result, Exception) or result is None:
            self.web_remove_listen.discard(text)
            return {'status': False,
                    'e_code': _('Failed to send remove command due to "{result}"').format(result=result)}
        return {'status': True}

    async def on_listen(
            self,
            client: pyrogram.Client,
            message: pyrogram.types.Message
    ):
        meta: Union[dict, None] = await super().on_listen(client, message)
        if meta is None:
            return None

        async def add_listen_chat(_link: str, _listen_chat: dict, _callback: Callable) -> bool:
            if _link not in _listen_chat:
                chat = None
                try:
                    chat = await self.user.get_chat(_link.split()[0])
                    if chat.is_forum:
                        raise PeerIdInvalid
                    handler = MessageHandler(_callback, filters=pyrogram.filters.chat(chat.id))
                    _listen_chat[_link] = handler
                    self.user.add_handler(handler)
                    return True
                except PeerIdInvalid:
                    try:
                        link_meta: list = _link.split()
                        link_length: int = len(link_meta)
                        if link_length >= 1:  # v1.6.7 修复内部函数add_listen_chat中,抛出PeerIdInvalid后,在获取链接时抛出ValueError错误。
                            l_link = link_meta[0]
                        else:
                            return False
                        m: dict = await parse_link(client=self.app.client, link=l_link)
                        topic_id = extract_topic_id_from_link(l_link, chat.is_forum if chat is not None else False)
                        chat_id = m.get('chat_id')
                        if topic_id:
                            filters = pyrogram.filters.chat(chat_id) & ListenTopicFilter(topic_id)
                        else:
                            filters = pyrogram.filters.chat(chat_id)
                        handler = MessageHandler(
                            _callback,
                            filters=filters
                        )
                        _listen_chat[_link] = handler
                        self.user.add_handler(handler)
                        return True
                    except ValueError as e:
                        await client.send_message(
                            chat_id=message.from_user.id,
                            reply_parameters=ReplyParameters(message_id=message.id),
                            link_preview_options=Bot.LINK_PREVIEW_OPTIONS,
                            text=_('Error reading channel "{link}" due to "{error}"').format(
                                link=_link,
                                error=e
                            )
                        )
                        log.error(_('Failed to resolve channel "{link}" due to "{error}"').format(
                            link=_link, error=e))
                        return False
                except Exception as e:
                    await client.send_message(
                        chat_id=message.from_user.id,
                        reply_parameters=ReplyParameters(message_id=message.id),
                        link_preview_options=Bot.LINK_PREVIEW_OPTIONS,
                        text=_('⚠️Unable to read\n`{link}`\n(see the terminal for details)').format(link=_link)
                    )
                    log.error(_('Error reading channel "{link}" due to "{error}"').format(
                        link=_link,
                        error=e
                    ))
                    return False
            else:
                text: str = f'{command} {_link}'
                from_web: bool = text in self.web_remove_listen
                if from_web:
                    self.web_remove_listen.discard(text)
                await self.cancel_listen(client, message, _link, command, from_web=from_web)
                return False

        links: list = meta.get('links')
        command: str = meta.get('command')
        if command == '/listen_download':
            last_message: Union[pyrogram.types.Message, None] = None
            for link in links:
                if await add_listen_chat(link, self.listen_download_chat, self.listen_download):
                    # 记录监听创建者,后续该监听触发的下载与通知都回到此人。
                    self.listen_download_owner[link] = message.from_user.id
                    # 登记创建者显示名,网页面板的「通知」板块据此展示"谁创建的任务"。
                    NoticeHub.add_owner(owner=message.from_user.id, user=message.from_user)
                    _meta = await parse_link(client=self.app.client, link=link)
                    if isinstance(_meta, dict) and _meta.get('chat_id') is not None:
                        self.listen_download_chat_owner[_meta.get('chat_id')] = message.from_user.id
                    if not last_message:
                        last_message: Union[pyrogram.types.Message, str, None] = await client.send_message(
                            chat_id=message.from_user.id,
                            reply_parameters=ReplyParameters(message_id=message.id),
                            link_preview_options=Bot.LINK_PREVIEW_OPTIONS,
                            text=_('✅Added `listen-and-download` channel:\n'))
                    last_message: Union[pyrogram.types.Message, None] = await self.safe_edit_message(
                        client=client,
                        message=message,
                        last_message_id=last_message.id,
                        text=safe_message(f'{extract_message_text(last_message)}\n{link}'),
                        entities=last_message.entities,
                        button_blocks=[
                            pyrogram.types.InputRichBlockButtons(buttons=[
                                pyrogram.types.RichMessageButton(
                                    BotButton.LOOKUP_LISTEN_INFO,
                                    callback_data=BotCallbackText.LOOKUP_LISTEN_INFO
                                )
                            ])
                        ]
                    )
                    p = _('Listen-and-download added, channel link: "{link}".').format(link=link)
                    console.log(p, style='#FF4689')
                    log.info(_('{prefix}Current listen download info: "{info}".').format(
                        prefix=p, info=list(self.listen_download_chat)))
        elif command == '/listen_forward':
            listen_link, target_link = links
            if await add_listen_chat(f'{listen_link} {target_link}', self.listen_forward_chat, self.listen_forward):
                # 记录监听转发的创建者,后续该监听触发的转发与通知都回到此人。
                self.listen_forward_owner[f'{listen_link} {target_link}'] = message.from_user.id
                # 登记创建者显示名,网页面板的「通知」板块据此展示"谁创建的任务"。
                NoticeHub.add_owner(owner=message.from_user.id, user=message.from_user)
                await client.send_rich_message(
                    chat_id=message.from_user.id,
                    reply_parameters=ReplyParameters(message_id=message.id),
                    rich_message=pyrogram.types.InputRichMessage(
                        blocks=[
                            pyrogram.types.InputRichBlockParagraph(text=rich_text(_(
                                '✅Added `listen-and-forward` channel:\n{listen_link} ➡️ {target_link}'
                            ).format(
                                listen_link=listen_link,
                                target_link=target_link
                            ))),
                            pyrogram.types.InputRichBlockButtons(buttons=[
                                pyrogram.types.RichMessageButton(
                                    BotButton.LOOKUP_LISTEN_INFO,
                                    callback_data=BotCallbackText.LOOKUP_LISTEN_INFO
                                )
                            ])
                        ],
                        skip_entity_detection=True
                    )
                )
                p = _('Added listen-and-forward, rule: "{origin} -> {target}".').format(
                    origin=listen_link,
                    target=target_link
                )
                console.log(p, style='#FF4689')
                log.info(_('{prefix}Current listen-and-forward info: "{info}".').format(
                    prefix=p,
                    info=list(self.listen_forward_chat)
                ))

    async def listen_download(
            self,
            client: pyrogram.Client,
            message: pyrogram.types.Message
    ):
        try:
            # 归属给创建该监听的人,使其收到下载完成通知。
            owner = self.listen_download_chat_owner.get(getattr(getattr(message, 'chat', None), 'id', None))
            await self.create_download_task(message_ids=message.link, single_link=True, owner=owner)
        except Exception as e:
            log.exception(_('Error in listen download due to "{error}"').format(error=e))

    def check_type(self, message: pyrogram.types.Message):
        for dtype, is_forward in self.gc.forward_type.items():
            if is_forward:
                result = getattr(message, dtype)
                if result:
                    return True
        return False

    async def listen_forward(
            self,
            client: pyrogram.Client,
            message: pyrogram.types.Message
    ):
        try:
            link: str = message.link
            meta = await parse_link(client=self.app.client, link=link)
            listen_chat_id = meta.get('chat_id')
            listen_topic_id = extract_topic_id_from_message(message)
            for m in self.listen_forward_chat:
                listen_link, target_link = m.split()
                _listen_link_meta = await parse_link(
                    client=self.app.client,
                    link=listen_link
                )
                _target_link_meta = await parse_link(
                    client=self.app.client,
                    link=target_link
                )
                _listen_chat_id = _listen_link_meta.get('chat_id')
                _listen_topic_id = extract_topic_id_from_link(
                    listen_link, getattr(getattr(message, 'chat', None), 'is_forum', False))
                _target_chat_id = _target_link_meta.get('chat_id')
                # me和self规则的来源用message.chat.id匹配收藏,其余规则沿用message.link的解析结果。
                if _listen_chat_id in ('me', 'self'):
                    is_source_match = message.chat.id == getattr(getattr(client, 'me', None), 'id', None)
                else:
                    is_source_match = listen_chat_id == _listen_chat_id
                    # 规则指定topic时,再校验消息的topic是否一致,避免同频道多话题规则互相误命中。
                    if _listen_topic_id is not None:
                        is_source_match = is_source_match and listen_topic_id == _listen_topic_id
                if is_source_match:
                    try:
                        media_group_ids = await message.get_media_group()
                        if not media_group_ids:
                            raise ValueError
                        if (
                                not self.gc.forward_type.get('video') or
                                not self.gc.forward_type.get('photo')
                        ):
                            log.warning(
                                _('Because photo or video forwarding is filtered, it will no longer be sent as a media group.'))
                            raise ValueError
                        if (
                                getattr(getattr(message, 'chat', None), 'is_creator', False) or
                                getattr(getattr(message, 'chat', None), 'is_admin', False)
                        ) and (
                                getattr(getattr(message, 'from_user', None), 'id', -1) ==
                                getattr(getattr(client, 'me', None), 'id', None)
                        ):
                            pass
                        elif (
                                getattr(getattr(message, 'chat', None), 'has_protected_content', False) or
                                getattr(getattr(message, 'sender_chat', None), 'has_protected_content', False) or
                                getattr(message, 'has_protected_content', False)
                        ):
                            raise ValueError
                        if not self.handle_media_groups.get(listen_chat_id):
                            self.handle_media_groups[listen_chat_id] = set()
                        if listen_chat_id in self.handle_media_groups and message.id not in self.handle_media_groups.get(
                                listen_chat_id):
                            ids: set = set()
                            for peer_message in media_group_ids:
                                peer_id = peer_message.id
                                ids.add(peer_id)
                            if ids:
                                old_ids: Union[None, set] = self.handle_media_groups.get(listen_chat_id)
                                if old_ids and isinstance(old_ids, set):
                                    old_ids.update(ids)
                                    self.handle_media_groups[listen_chat_id] = old_ids
                                else:
                                    self.handle_media_groups[listen_chat_id] = ids
                            await self.forward(
                                client=client,
                                message=message,
                                message_id=message.id,
                                origin_chat_id=_listen_chat_id,
                                target_chat_id=_target_chat_id,
                                target_link=target_link,
                                download_upload=False,
                                media_group=sorted(ids),
                                owner=self.listen_forward_owner.get(m)
                            )
                            break
                        break
                    except ValueError:
                        pass
                    await self.forward(
                        client=client,
                        message=message,
                        message_id=message.id,
                        origin_chat_id=_listen_chat_id,
                        target_chat_id=_target_chat_id,
                        target_link=target_link,
                        download_upload=True,
                        owner=self.listen_forward_owner.get(m)
                    )
        except (ValueError, KeyError, UsernameInvalid, ChatWriteForbidden) as e:
            log.error(
                _('Error in listen forward due to "{error}". The channel nature may have changed, including but not limited to (channel dissolved, channel name changed, channel type changed, the account has no upload permission in the target channel, the account was removed from the current channel).').format(
                    error=e))
        except Exception as e:
            log.exception(_('Error in listen forward due to "{error}"').format(error=e))

    async def handle_forwarded_media(
            self,
            user_client: pyrogram.Client,
            user_message: pyrogram.types.Message
    ):
        chat_id = user_message.from_user.id
        message_id = user_message.id
        # 登记创建者显示名,网页面板的「通知」板块据此展示"谁创建的任务"。
        NoticeHub.add_owner(owner=chat_id, user=user_message.from_user)
        origin_message = user_message.forward_origin
        origin_message_id = getattr(origin_message, 'message_id', None)
        origin_chat = getattr(origin_message, 'chat', None) or getattr(origin_message, 'sender_chat', None)
        origin_date = getattr(origin_message, 'date', None)
        if origin_message_id is not None:
            user_message.id = origin_message_id  # 用源消息id替换私聊转发id,使去重键与文件名基于源消息。
        if origin_chat is not None:
            user_message.chat = origin_chat  # 用源频道替换私聊框,使链接与%CHAT_NAME%等占位符指向源频道。
        if origin_date is not None:
            user_message.date = origin_date  # 用源消息发送时间替换转发时间,使网页面板日期列显示原发送时间。
        link = user_message.link or message_id
        last_message = await self.bot.send_message(
            chat_id=chat_id,
            text=_('🔄Processing forwarded content `{link}`...').format(link=link)
        )
        try:
            task = await self.create_download_task(
                message_ids=user_message,
                diy_download_type=[__ for __ in DownloadType()],
                single_link=True,
                owner=user_message.from_user.id
            )
            if task.get('status') == DownloadStatus.DOWNLOADING:
                await last_message.edit_text(text=_('✅Download task `{link}` created.').format(
                    link=link
                ))
            else:
                error_msg = task.get('e_code', {}).get('error_msg', _('Unknown error.'))
                await last_message.edit_text(
                    text=_('❌Unable to create download task `{link}`\n{error}').format(
                        link=link,
                        error=error_msg
                    ))
        except Exception as e:
            log.error(_('Failed to get the original message due to "{error}"').format(
                error=e))
            await last_message.edit_text(text=_('❌Unable to create download task `{link}`\n{error}').format(
                link=link,
                error=e
            ))

    @staticmethod
    def cancel_task_from_web(
            link: Union[str, int, None] = None,
            message_id: Union[int, str, None] = None,
            chat_id: Union[int, str, None] = None
    ) -> int:
        """由网页面板触发取消下载,只做状态标记,传输循环会在下一分块或暂停轮询时响应。"""
        return DownloadTask.request_cancel(link=link, message_id=message_id, chat_id=chat_id)

    @staticmethod
    def cancel_upload_from_web(
            chat_id: Union[str, int, None] = None,
            file_path: Union[str, None] = None
    ) -> int:
        """由网页面板触发取消上传,标记状态并cancel分片协程,worker会跳过已取消的任务。"""
        return UploadTask.request_cancel(chat_id=chat_id, file_path=file_path)

    async def resume_download(
            self,
            message: pyrogram.types.Message,
            file_name: str,
            progress: Callable = None,
            progress_args: tuple = (),
            chunk_size: int = 1024 * 1024,
            compare_size: Union[int, None] = None,  # 不为None时,将通过大小比对判断是否为完整文件。
            download_type: str = None
    ) -> str:
        temp_path = f'{file_name}.temp'
        if os.path.exists(file_name) and compare_size:
            local_file_size: int = get_file_size(file_path=file_name)
            if compare_file_size(a_size=local_file_size, b_size=compare_size):
                console.log(
                    _('「📥Download task」[Resume]:"{file}",[Status]:[Already exists]').format(file=file_name))
                return file_name
            else:
                result: str = safe_replace(origin_file=file_name, overwrite_file=temp_path).get('e_code')
                log.warning(result) if result is not None else None
                log.warning(
                    _('Incomplete file, size: {file_size}/{compare_size}; renaming as cache: "{file_name}" -> "{temp_path}".').format(
                        file_size=get_file_size(file_name),
                        compare_size=compare_size,
                        file_name=file_name,
                        temp_path=temp_path
                    ))
        if os.path.exists(temp_path) and compare_size:
            local_file_size: int = get_file_size(file_path=temp_path)
            if compare_file_size(a_size=local_file_size, b_size=compare_size):
                console.log(
                    _('「📥Download task」[Resume]:"{file}",[Status]:[Already exists]').format(file=temp_path))
                result: str = safe_replace(origin_file=temp_path, overwrite_file=file_name).get('e_code')
                log.warning(result) if result is not None else None
                return file_name
            elif local_file_size > compare_size:
                safe_delete(temp_path)
                log.warning(
                    _('Invalid cache file "{temp_path}" removed ([Error size]: {local_file_size} > [Actual size]: {compare_size}).').format(
                        temp_path=temp_path,
                        local_file_size=local_file_size,
                        compare_size=compare_size
                    ))
        downloaded = os.path.getsize(temp_path) if os.path.exists(temp_path) else 0  # 获取已下载的字节数。
        cancelled: bool = False  # 网页发起取消时中止后续写入,保留已接收分块交由完成回调清理。
        if downloaded == 0:
            mode = 'wb'
        else:
            mode = 'r+b'
            console.log(
                _('「📥Download task」[Resume]:"{file}",[Error size]:{size}.').format(
                    file=file_name,
                    size=MetaData.suitable_units_display(downloaded)
                ))
        try:
            with open(file=temp_path, mode=mode) as f:
                skip_chunks: int = downloaded // chunk_size  # 计算要跳过的块数。
                aligned_size: int = skip_chunks * chunk_size  # 与服务端offset单位(1MiB)对齐,丢弃未对齐的尾部。
                if aligned_size != downloaded:
                    f.truncate(aligned_size)  # 截断错位的尾巴,避免续传后文件尺寸偏大。
                    log.warning(
                        _('Cache file "{temp_path}" is not block-aligned, "{downloaded}" -> "{aligned_size}", truncated.').format(
                            temp_path=temp_path,
                            downloaded=downloaded,
                            aligned_size=aligned_size
                        ))
                    downloaded = aligned_size
                f.seek(aligned_size)
                if skip_chunks == 0:  # 只有发生跳块续传时才记info,全新下载降为debug避免日志文件堆积无效记录。
                    log.debug(
                        _('Processing "{temp_path}" needs to skip blocks: "{downloaded}//{chunk_size}={skip_chunks}", file pointer moved to "{downloaded_pos}".').format(
                            temp_path=temp_path,
                            downloaded=downloaded,
                            chunk_size=chunk_size,
                            skip_chunks=skip_chunks,
                            downloaded_pos=downloaded
                        ))
                else:
                    log.info(
                        _('Processing "{temp_path}" needs to skip blocks: "{downloaded}//{chunk_size}={skip_chunks}", file pointer moved to "{downloaded_pos}".').format(
                            temp_path=temp_path,
                            downloaded=downloaded,
                            chunk_size=chunk_size,
                            skip_chunks=skip_chunks,
                            downloaded_pos=downloaded
                        ))
                while True:
                    try:
                        async with aclosing(self.app.client.stream_media(
                                message=message,
                                offset=skip_chunks,
                                download_type=download_type
                        )) as chunks:
                            async for chunk in chunks:
                                # 网页取消:立即停止写入,不把未完成的分块落盘为正式文件。
                                if DownloadTask.is_cancelled(message, getattr(message, 'id', None)):
                                    cancelled = True
                                    break
                                # 全局暂停时挂起当前传输,恢复后从中断处继续。
                                # 用超时轮询而非纯wait,使暂停期间发起的取消能在半个轮询周期内响应。
                                while self.app.is_paused:
                                    try:
                                        await asyncio.wait_for(self.pause_event.wait(), timeout=0.5)
                                    except asyncio.TimeoutError:
                                        pass
                                    if DownloadTask.is_cancelled(message, getattr(message, 'id', None)):
                                        cancelled = True
                                        break
                                if cancelled:
                                    break
                                f.write(chunk)
                                downloaded += len(chunk)
                                progress(downloaded, *progress_args)
                        if cancelled:
                            break
                        break
                    except AuthBytesInvalid as e:
                        log.warning(
                            _('The provided authorization bytes are invalid (possibly a temporary issue) due to "{error}"').format(
                                error=e
                            ))
                        break
                    except FileReferenceExpired as e:
                        try:
                            chat_id = message.chat.id
                            message_id = message.id
                            log.warning(
                                _('"{message_id}" file reference expired, re-fetching the message to refresh the reference due to "{error}"').format(
                                    message_id=message_id,
                                    error=e
                                ))
                            message = await self.app.client.get_messages(chat_id=chat_id, message_ids=message_id)
                            log.info(_('"{message_id}" file reference re-fetched.').format(message_id=message_id))
                            skip_chunks: int = downloaded // chunk_size
                            aligned_size: int = skip_chunks * chunk_size
                            if aligned_size != downloaded:
                                f.truncate(aligned_size)
                                log.warning(
                                    _('Cache file "{temp_path}" is not block-aligned, "{downloaded}" -> "{aligned_size}", truncated.').format(
                                        temp_path=temp_path,
                                        downloaded=downloaded,
                                        aligned_size=aligned_size
                                    ))
                                downloaded = aligned_size
                            f.seek(aligned_size)
                        except Exception as refresh_error:
                            log.error(_('Failed to re-fetch the file reference due to "{error}"').format(
                                error=refresh_error
                            ))
                            break
                    except (FloodWait, FloodPremiumWait) as e:
                        amount = e.value
                        ConnectionStatus.enter_flood(
                            _('[{client_name}] Too many download requests, wait {seconds} seconds before continuing.').format(
                                client_name=self.app.client.name,
                                seconds=amount
                            )
                        )
                        try:
                            await asyncio.sleep(amount)
                        finally:
                            ConnectionStatus.leave_flood()  # 取消打断sleep时也必须配对,否则限流计数泄漏、状态栏永久残留。
        except PermissionError as e:
            log.error(
                _('Unable to open temporary file "{temp_path}" in "{mode}" mode due to "{error}"').format(
                    mode=mode,
                    temp_path=temp_path,
                    error=e
                ))
            raise
        if cancelled:
            return file_name  # 缓存清理统一由完成回调负责。
        if compare_size is None or compare_file_size(a_size=downloaded, b_size=compare_size):
            __cache_temp_size: int = os.path.getsize(temp_path) if os.path.exists(temp_path) else 0
            result: str = safe_replace(origin_file=temp_path, overwrite_file=file_name).get('e_code')
            log.warning(result) if result is not None else None
            log.debug(
                _('Download complete, size: {local_size}/{remote_size}, renamed: "{temp_path}" -> "{file_name}".').format(
                    local_size=__cache_temp_size,
                    remote_size=compare_size,
                    temp_path=temp_path,
                    file_name=file_name
                ))
        return file_name

    def get_media_meta(self, message: pyrogram.types.Message, dtype) -> Dict[str, Union[int, str]]:
        """获取媒体元数据。"""
        file_id: int = getattr(message, 'id')
        temp_file_path: str = self.app.get_temp_file_path(message, dtype)
        _sever_meta = getattr(message, dtype)
        sever_file_size: int = getattr(_sever_meta, 'file_size')
        file_name: str = split_path(temp_file_path).get('file_name')
        save_directory: str = os.path.join(self.env_save_directory(message), file_name)
        format_file_size: str = MetaData.suitable_units_display(sever_file_size)
        return {
            'file_id': file_id,
            'temp_file_path': temp_file_path,
            'sever_file_size': sever_file_size,
            'file_name': file_name,
            'save_directory': save_directory,
            'format_file_size': format_file_size
        }

    async def __download_scheduler(self) -> None:
        """下载调度器,按最大并发数依次把排队中的消息派发为下载任务。"""
        while True:
            item: Union[dict, None] = None
            dispatched: bool = False
            # 全局暂停时不派发新下载任务,等待恢复后再继续。
            if self.app.is_paused:
                await self.pause_event.wait()
                continue
            try:
                while self.app.current_task_num < self.app.user_config.max_download_task:
                    item = DownloadTask.pick_pending()
                    if item is None:
                        break
                    task: DownloadTask = DownloadTask.get(item.get('link'))
                    message: pyrogram.types.Message = item.get('message')
                    # 标记该消息正在下载,防止其他任务(如媒体组与组内?single)并发下载同一消息导致数据竞争。
                    dl_key = DownloadTask.download_key(message)
                    if dl_key is not None:
                        DownloadTask.DOWNLOADING_KEYS.add(dl_key)
                    task.set_item_status(message_id=message.id, status=DownloadStatus.DOWNLOADING)
                    started: bool = await self.__add_task(
                        chat_id=item.get('chat_id'),
                        link_type=item.get('link_type'),
                        link=item.get('link'),
                        message=message,
                        retry=item.get('retry'),
                        with_upload=item.get('with_upload'),
                        diy_download_type=item.get('diy_download_type')
                    )
                    if not started and dl_key is not None:
                        DownloadTask.DOWNLOADING_KEYS.discard(dl_key)  # 谁加锁谁释放:本次派发未启动下载时回收自己加的锁,已启动的由完成回调释放。
                    dispatched = True
            except asyncio.CancelledError:
                if item is not None:
                    task: DownloadTask = DownloadTask.get(item.get('link'))
                    task.set_item_status(message_id=item.get('message').id, status=DownloadStatus.PENDING)
                    dl_key = DownloadTask.download_key(item.get('message'))
                    if dl_key is not None:
                        DownloadTask.DOWNLOADING_KEYS.discard(dl_key)
                raise
            except Exception as e:
                log.exception(_('Error dispatching tasks in the download scheduler due to "{error}"').format(
                    error=e
                ))
                if item is not None:  # 出错的任务直接出队,避免调度器反复重试同一条消息。
                    task: DownloadTask = DownloadTask.get(item.get('link'))
                    task.remove_item(message_id=item.get('message').id)
                    dl_key = DownloadTask.download_key(item.get('message'))
                    if dl_key is not None:
                        DownloadTask.DOWNLOADING_KEYS.discard(dl_key)
            if dispatched:
                continue
            self.event.clear()  # 等待任意任务完成以释放下载槽位,超时后重新检查队列避免空转。
            try:
                await asyncio.wait_for(self.event.wait(), timeout=0.5)
            except asyncio.TimeoutError:
                pass

    async def __add_task(
            self,
            chat_id: Union[str, int],
            link_type: str,
            link: str,
            message: Union[pyrogram.types.Message, list],
            retry: dict,
            with_upload: Optional[dict] = None,
            diy_download_type: Optional[list] = None
    ) -> bool:
        """处理下载派发并返回是否已启动下载协程:True表示协程已启动,占用标记移交完成回调释放;False表示未启动协程,由调度器回收标记。"""
        retry_count = retry.get('count')
        retry_id = retry.get('id')
        if isinstance(message, list):
            started_all: bool = True
            for _message in message:
                if retry_count != 0:
                    if _message.id == retry_id:
                        started_all = (await self.__add_task(chat_id, link_type, link, _message, retry, with_upload,
                                                             diy_download_type)) and started_all
                        break
                else:
                    started_all = (await self.__add_task(chat_id, link_type, link, _message, retry, with_upload,
                                                         diy_download_type)) and started_all
            return started_all
        else:
            _task = None
            task: DownloadTask = DownloadTask.get_or_create(link)
            download_type: list = diy_download_type if diy_download_type else self.app.user_config.download_type
            valid_dtype: str = get_message_dtype(message, download_type)  # 按下载配置判定消息类型,实况照片是否优先取决于配置。
            if valid_dtype in download_type:
                # 如果是匹配到的消息类型就创建任务。
                console.log(
                    _('「📥Download task」[Channel]:"{chat_id}",[Link]:"{link}",[Link type]:{link_type}.').format(
                        chat_id=chat_id,
                        link=link,
                        link_type=_(link_type)
                    )
                )
                task.set_item_status(message_id=message.id, status=DownloadStatus.DOWNLOADING)
                # 若保存路径含 %MESSAGE_ID% 通配符,预取媒体组成员 id 列表并缓存。
                # collect_message_id 内部自行判断是否含通配符,命中缓存则不再发请求。
                await collect_message_id(message, self.app.user_config.save_directory, self.media_group_ids_cache)
                file_id, temp_file_path, sever_file_size, file_name, save_directory, format_file_size = \
                    self.get_media_meta(
                        message=message,
                        dtype=valid_dtype).values()
                retry['id'] = file_id
                if is_file_duplicate(
                        save_directory=save_directory,
                        sever_file_size=sever_file_size
                ):  # 检测是否存在。
                    self.download_complete_callback(
                        sever_file_size=sever_file_size,
                        temp_file_path=temp_file_path,
                        link=link,
                        message=message,
                        file_name=file_name,
                        retry_count=retry_count,
                        file_id=file_id,
                        format_file_size=format_file_size,
                        task_id=None,
                        with_upload=with_upload,
                        diy_download_type=diy_download_type,
                        _future=save_directory
                    )
                else:
                    console.log(_(
                        '「📥Download task」[File]:"{file}",[Size]:{size},[Type]:{type},[Status]:Downloading.'
                    ).format(
                        file=file_name,
                        size=format_file_size,
                        type=_(normalize_msgid(self.app.get_file_type(message, file_name, DownloadStatus.DOWNLOADING)))
                    ))
                    ChatInfo.add(chat=getattr(message, 'chat', None), chat_id=chat_id)
                    task_id = self.pb.progress.add_task(
                        description='📥',
                        channel=str(chat_id),
                        filename=truncate_display_filename(file_name),
                        fullname=file_name,  # 完整文件名供网页面板展示,filename按终端宽度截断仅供终端显示。
                        info=f'0.00B/{format_file_size}',
                        total=sever_file_size
                    )
                    task.update_member(
                        message_id=message.id,
                        status=DownloadStatus.DOWNLOADING,
                        name=file_name,
                        size=format_file_size,
                        size_byte=sever_file_size,
                        date=str(getattr(message, 'date', '') or ''),
                        task_id=task_id
                    )
                    _task = self.loop.create_task(
                        self.resume_download(
                            message=message,
                            file_name=temp_file_path,
                            progress=self.pb.download,
                            progress_args=(
                                sever_file_size,
                                self.pb.progress,
                                task_id
                            ),
                            compare_size=sever_file_size,
                            download_type=valid_dtype
                        )
                    )
                    # 复用现有item记录协程句柄,网页取消时直接cancel打断任意层级的限流等待。
                    running_item: Union[dict, None] = task.items.get(message.id)
                    if running_item is not None:
                        running_item['task'] = _task
                    self.app.increase_task_num()
                    MetaData.print_current_task_num(
                        prompt=_('[Current download tasks]'),
                        num=self.app.current_task_num
                    )
                    _task.add_done_callback(
                        partial(
                            self.download_complete_callback,
                            sever_file_size,
                            temp_file_path,
                            link,
                            message,
                            file_name,
                            retry_count,
                            file_id,
                            format_file_size,
                            task_id,
                            with_upload,
                            diy_download_type
                        )
                    )
            else:
                task.remove_item(message_id=message.id)  # 被忽略的类型直接出队。
                task.member_num = max(task.member_num - 1, 0)  # 不支持或被忽略的类型不计入总数,避免链接状态的剩余条数无法归零。
                _error = _('Unsupported or ignored type (cancelled)')
                try:
                    __, ___, sever_file_size, file_name, ____, format_file_size = self.get_media_meta(
                        message=message,
                        dtype=valid_dtype
                    ).values()
                    if file_name:
                        console.log(
                            _('「📥Download task」[File]:"{file}",[Size]:{size},[Type]:{type},[Status]:Skipped.').format(
                                file=file_name,
                                size=format_file_size,
                                type=_(
                                    normalize_msgid(self.app.get_file_type(message, file_name, DownloadStatus.SKIP)))
                            )
                        )
                        task.set_error(key=file_name, value=_error)
                        task.update_member(
                            message_id=message.id,
                            status=DownloadStatus.SKIP,
                            name=file_name,
                            size=format_file_size,
                            size_byte=sever_file_size,
                            date=str(getattr(message, 'date', '') or ''),
                            note=_error
                        )
                    else:
                        raise Exception(_('Unsupported or ignored type'))
                except Exception as e:
                    task.set_error(value=_error)
                    task.update_member(message_id=message.id, status=DownloadStatus.SKIP, note=_error)
                    console.log(
                        _('「📥Download task」[Channel]:"{chat_id}",[Link]:"{link}",[Link type]:{error}').format(
                            chat_id=chat_id,
                            link=link,
                            error=_error
                        )
                    )
                    log.info(
                        _('Skipped downloading "{link}", unsupported or ignored type due to "{error}"').format(
                            link=link,
                            error=e
                        ))
            self.queue.put_nowait(_task) if _task else None
            return _task is not None  # 下载协程已启动为True(占用随协程移交);跳过未启动为False由调度器回收锁。

    def __check_download_finish(
            self,
            message: pyrogram.types.Message,
            sever_file_size: int,
            temp_file_path: str,
            save_directory: str,
            with_move: bool = True
    ) -> bool:
        """检测文件是否下完。"""
        temp_ext: str = '.temp'
        local_file_size: int = get_file_size(file_path=temp_file_path, temp_ext=temp_ext)
        format_local_size: str = MetaData.suitable_units_display(local_file_size)
        format_sever_size: str = MetaData.suitable_units_display(sever_file_size)
        _file_path: str = os.path.join(save_directory, split_path(temp_file_path).get('file_name'))
        file_path: str = _file_path[:-len(temp_ext)] if _file_path.endswith(temp_ext) else _file_path
        if compare_file_size(a_size=local_file_size, b_size=sever_file_size):
            if with_move:
                result: str = move_to_save_directory(
                    temp_file_path=temp_file_path,
                    save_directory=save_directory
                ).get('e_code')
                log.warning(result) if result is not None else None
            console.log(
                _('「📥Download task」[File]:"{file}",[Size]:{size},[Type]:{type},[Status]:Success.').format(
                    file=file_path,
                    size=format_local_size,
                    type=_(normalize_msgid(self.app.get_file_type(message, temp_file_path, DownloadStatus.SUCCESS)))
                ),
            )
            return True
        console.log(
            _('「📥Download task」[File]:"{file}",[Error size]:{size},[Actual size]:{actual_size},[Type]:{type},[Status]:Failure.').format(
                file=file_path,
                size=format_local_size,
                actual_size=format_sever_size,
                type=_(normalize_msgid(self.app.get_download_type(message, DownloadStatus.FAILURE)))
            )
        )
        return False

    @DownloadTask.on_complete
    def download_complete_callback(
            self,
            sever_file_size,
            temp_file_path,
            link,
            message,
            file_name,
            retry_count,
            file_id,
            format_file_size,
            task_id,
            with_upload,
            diy_download_type,
            _future
    ):
        # 下载结束(成功/跳过/失败/取消)后释放该消息的占用标记,允许其他任务继续处理同一条消息。
        dl_key = DownloadTask.download_key(message)
        if dl_key is not None:
            DownloadTask.DOWNLOADING_KEYS.discard(dl_key)
        download_task: Union[DownloadTask, None] = DownloadTask.get(link)
        if download_task is not None:
            download_task.remove_item(message_id=message.id)  # 处理完毕,从队列中移除。
        # 网页取消:成员状态已在请求时置CANCELLED,此处只做计数与进度条收尾,不判定成功也不重试。
        if DownloadTask.is_cancelled(message, message.id):
            DownloadTask.clear_cancel_keys(message, message.id)
            # 协程被直接cancel时不会走到resume_download末尾的清理,此处统一删除未完成缓存。
            safe_delete(f'{temp_file_path}.temp')
            if task_id is not None:
                self.app.decrease_task_num()
                self.event.set()
                self.pb.progress.remove_task(task_id=task_id)
                self.queue.task_done()  # 与排队下载任务的queue.get配对,跳过路径未入队不能调用。
            return None, None
        if task_id is None:
            if retry_count == 0:
                console.log(
                    _('「📥Download task」[Already exists]:"{file}"').format(file=_future)
                )
                console.log(_(
                    '「📥Download task」[File]:"{file}",[Size]:{size},[Type]:{type},[Status]:Skipped.'
                ).format(
                    file=file_name,
                    size=format_file_size,
                    type=_(normalize_msgid(self.app.get_file_type(message, file_name, DownloadStatus.SKIP)))
                ), style='#e6db74')
                if download_task is not None:
                    download_task.update_member(  # 文件已存在,标记为跳过。
                        message_id=message.id,
                        status=DownloadStatus.SKIP,
                        name=file_name,
                        size=format_file_size,
                        size_byte=sever_file_size,
                        date=str(getattr(message, 'date', '') or '')
                    )
                self.storage_download(
                    message=message,
                    link=link,
                    file_name=file_name,
                    file_size=sever_file_size,
                    status=DownloadStatus.SKIP
                )
                if self.uploader:
                    if with_upload and isinstance(with_upload, dict):
                        with_upload['message_id'] = message.id
                        with_upload['media_group'] = message.get_media_group() if getattr(message, 'media_group_id', False) else None  # @formatter:off
                        with_upload['caption'] = getattr(message, 'caption', None)
                        with_upload['caption_entities'] = getattr(message, 'caption_entities', None)
                        self.uploader.download_upload(
                            with_upload=with_upload,
                            file_path=os.path.join(self.env_save_directory(message), file_name)
                        )
        else:
            self.app.decrease_task_num()
            self.event.set()  # v1.3.4 修复重试下载被阻塞的问题。
            if self.__check_download_finish(
                    message=message,
                    sever_file_size=sever_file_size,
                    temp_file_path=temp_file_path,
                    save_directory=self.env_save_directory(message),
                    with_move=True
            ):
                try:
                    if SaveDirectoryPrefix.MESSAGE_ID_WITH_ENTITIES in self.app.user_config.save_directory:
                        save_message_entities(
                            message, self.env_save_directory(message), self.media_group_ids_cache)
                    MetaData.print_current_task_num(
                        prompt=_('[Current download tasks]'),
                        num=self.app.current_task_num
                    )
                    if download_task is not None:
                        download_task.clear_error(key=file_name)  # 下载成功(含重试成功),清除该文件此前的失败记录。
                        download_task.remove_fail(message_id=message.id)
                        download_task.update_member(
                            message_id=message.id,
                            status=DownloadStatus.SUCCESS,
                            name=file_name,
                            size=format_file_size,
                            size_byte=sever_file_size,
                            date=str(getattr(message, 'date', '') or '')
                        )
                    self.storage_download(
                        message=message,
                        link=link,
                        file_name=file_name,
                        file_size=sever_file_size,
                        status=DownloadStatus.SUCCESS
                    )
                    if self.uploader:
                        if with_upload and isinstance(with_upload, dict):
                            with_upload['message_id'] = message.id
                            with_upload['media_group'] = message.get_media_group() if getattr(message, 'media_group_id', False) else None  # @formatter:off
                            with_upload['caption'] = getattr(message, 'caption', None)
                            with_upload['caption_entities'] = getattr(message, 'caption_entities', None)
                            self.uploader.download_upload(
                                with_upload=with_upload,
                                file_path=os.path.join(self.env_save_directory(message), file_name)
                            )
                finally:
                    self.queue.task_done()  # 收尾(实体落盘/上传/状态更新)即使出错也必配平,杜绝 queue.join() 卡死。
            else:
                # 用任务锁定的重试上限判定(download_task为None时回退当前配置),避免运行中修改重试次数让正在重试的任务按新上限被判死。
                _max_retry = getattr(download_task, 'max_retry', None) or self.app.user_config.max_download_retries
                if retry_count < _max_retry:
                    retry_count += 1
                    # 无链接消息的link是纯数字id,无法作为链接重新解析,重试时改用message对象重新入队。
                    retry_ids = message if link.isdigit() else link  # v2.1.9 修复无链接（纯数字）消息无法重试的问题。
                    DownloadTask.PENDING_ENQUEUE.add(retry_ids) if isinstance(retry_ids, str) else None
                    task = self.loop.create_task(
                        self.create_download_task(
                            message_ids=retry_ids,
                            retry={'id': file_id, 'count': retry_count, 'link': link},
                            with_upload=with_upload,
                            diy_download_type=diy_download_type
                        )
                    )
                    self.pending_retry_tasks.add(task)  # 登记待执行的重试任务,防止主循环提前退出。
                    task.add_done_callback(
                        partial(
                            self.__retry_call,
                            _('[Re-download]:"{file}",[Retry times]:{retry}/{max_retry}.').format(
                                file=file_name,
                                retry=retry_count,
                                max_retry=_max_retry
                            )
                        )
                    )
                else:
                    _error = _('(Maximum retries reached: {_max_retry})').format(_max_retry=_max_retry)
                    console.log(
                        _('「📥Download task」[File]:"{file}",[Size]:{size},[Type]:{type},[Status]:Failure{error}').format(
                            file=file_name,
                            size=format_file_size,
                            type=_(
                                normalize_msgid(self.app.get_file_type(message, file_name, DownloadStatus.FAILURE))),
                            error=_error
                        )
                    )
                    download_task.set_error(key=file_name, value=_error)
                    download_task.add_fail(message_id=message.id)  # 重试耗尽,记录为彻底失败,不再计入排队数量。
                    download_task.update_member(
                        message_id=message.id,
                        status=DownloadStatus.FAILURE,
                        name=file_name,
                        size=format_file_size,
                        size_byte=sever_file_size
                    )
                    self.storage_download(
                        message=message,
                        link=link,
                        file_name=file_name,
                        file_size=sever_file_size,
                        status=DownloadStatus.FAILURE,
                        error_msg=_error
                    )
                    self.bot_task_link.discard(link)
                    self.queue.task_done()
                link, file_name = None, None
            self.pb.progress.remove_task(task_id=task_id)
        return link, file_name

    async def download_chat(
            self,
            chat_id: str,
            callback_query: pyrogram.types.CallbackQuery
    ) -> Union[list, None]:
        async def _progress(
                _text: str,
                _entities: Union[list, None],
                _button_blocks: list
        ) -> Union[pyrogram.types.Message, None]:
            while True:
                try:
                    return await callback_query.message.edit_text(
                        rich_message=pyrogram.types.InputRichMessage(
                            blocks=[
                                pyrogram.types.InputRichBlockParagraph(text=rich_text(_text)),
                                *_button_blocks
                            ],
                            skip_entity_detection=True
                        )
                    )
                except MessageNotModified:
                    return callback_query.message  # 文本本就相同,属良性no-op,按成功处理使外层照常更新时间戳,避免忙等重试。
                except (FloodWait, FloodPremiumWait) as _e:
                    _amount = _e.value
                    ConnectionStatus.enter_flood(
                        _('[{client_name}] Too many requests to edit the message, wait {seconds} seconds before continuing.').format(
                            client_name=self.app.client.name,
                            seconds=_amount
                        )
                    )
                    await asyncio.sleep(_amount)
                    ConnectionStatus.leave_flood()
                except Exception as _e:
                    log.info(
                        _('During the /download_chat command, failed to update the progress message, skipped this update due to "{error}"').format(
                            error=_e
                        ))
                    return

        origin_callback_query_text: str = extract_message_text(callback_query.message)
        _setup_text = _(
            '{text}\n⏳ Scanning all matching messages in this channel, please wait.\n💡 Ignore the frequent request warnings in the terminal, they do not affect the download.').format(
            text=origin_callback_query_text
        )
        cq = await _progress(
            _text=_setup_text,
            _entities=callback_query.message.entities,
            _button_blocks=KeyboardButton.single_button(
                text=BotButton.RETRIEVE_MESSAGE,
                callback_data=BotCallbackText.NULL
            )
        )
        # _progress通用异常时返回None,此处回退到意图发出的setup文案(而非消息对象),避免callback_query_text退化成编辑前的原始文案,保证后续进度消息拼接一致。
        callback_query_text: str = extract_message_text(cq) if cq is not None else _setup_text
        last_displayed_count: int = -1  # 记录上次显示的数量,初始化为-1确保第一次一定更新。
        search_icon: str = '🔎'  # 检索阶段的放大镜图标,仅在匹配数实际增长时于🔎/🔍间翻转。
        last_update_time: float = 0  # 记录上次更新的时间戳。
        update_interval: float = 5.0  # 基准更新间隔(秒),各阶段按实时计数每满1百条放大一档,上限600秒。

        try:
            _filter = Filter()
            download_chat_filter: Union[dict, None] = None
            for i in self.download_chat_filter:
                if chat_id == i:
                    download_chat_filter = self.download_chat_filter.get(chat_id)
            if not download_chat_filter:
                return None
            if not isinstance(download_chat_filter, dict):
                return None
            # chat_id可能是整数(私密频道链接解析为int)或字符串(公开频道用户名),统一按字符串前缀判断。
            chat_id: Union[str, int] = int(chat_id) if str(chat_id).startswith('-') else chat_id
            date_filter: DateRangeFilter = download_chat_filter.get('date_range')
            start_date = date_filter.start_date
            end_date = date_filter.end_date
            download_type: DownloadTypeFilter = download_chat_filter.get('download_type')
            keyword_filter: KeywordFilter = download_chat_filter.get('keyword', KeywordFilter())
            match_file_name: bool = keyword_filter.match_file_name
            case_sensitive: bool = keyword_filter.case_sensitive
            match_caption: bool = keyword_filter.match_caption
            include_comment: bool = download_chat_filter.get('comment', False)
            topic: dict = download_chat_filter.get('topic', {})
            excluded_topics: set = {topic_key.split('(')[0] for topic_key, status in topic.items() if not status}
            # 归属者取点击"开始下载"按钮的人(callback_query 发起者即命令发起者,私聊场景下一致),
            # 无需在 filter 配置里额外存 owner。
            owner = callback_query.from_user.id
            # 登记创建者显示名,使本命令产生的通知与其它入口显示一致。
            NoticeHub.add_owner(owner=owner, user=callback_query.from_user)
            active_keywords = [k for k, v in keyword_filter.keyword.items() if v]
            diy_download_type: list = [__ for __ in DownloadType()]  # 检索阶段即时创建下载任务共用,提前构造避免第三阶段重复定义。
            instant_album_groups: set = set()  # 已即时创建过任务的media_group_id,避免遍历结束后的补建循环重复创建。
            links: list = []
            # 第一阶段,收集匹配的消息。
            messages_to_download = []
            matched_message_ids: set = set()  # 已处理过的(chat_id, message_id),含被类型/日期过滤掉但已判定过的成员,避免媒体组展开后重复处理。
            media_group_matched: set = set()  # 已展开过的media_group_id,避免对同一媒体组重复调用get_media_group。
            media_group_added: set = set()  # 已入选的media_group_id:媒体组整组只占一条链接,避免同一相册被拆成多条链接。
            album_members: dict = {}  # media_group_id -> 该组已按类型/日期逐个筛选通过的成员;下发时整组打包,不再RPC展开。
            matched_file_count: int = 0  # 实际选中的媒体(文件)数,媒体组按成员计,用于检索进度显示。
            media_group_thread_id: dict = {}  # 媒体组评论区所在的首条成员(最小message id)id,供第二阶段检索评论区时使用。
            extra_comment_ids: set = set()  # 被类型过滤掉但评论区有内容的消息 id(非媒体组),需单独扫描其评论。
            downloaded_message_ids: set = set()  # 已进入下载列表的消息(chat_id, message_id),用于快速判断消息是否因类型被过滤。
            search_icon = flip_emoji(search_icon, advanced=True, emoji=Emoji.SEARCH)  # 首次展示检索进度,翻转一次放大镜图标。
            await _progress(
                _text=_('{text}\n{icon}Searching messages, {count} messages matched.').format(
                    text=callback_query_text,
                    icon=search_icon,
                    count=0
                ),
                _entities=callback_query.message.entities,
                _button_blocks=KeyboardButton.single_button(
                    text=BotButton.RETRIEVE_MESSAGE,
                    callback_data=BotCallbackText.NULL)
            )
            async for message in self.app.client.get_chat_history(
                    chat_id=chat_id,
                    reverse=True
            ):
                # 论坛消息按话题id收窄,未关闭任何话题时不做干预,后续过滤与媒体组逻辑原样生效。
                if excluded_topics and str(getattr(message, 'message_thread_id', None) or 1) in excluded_topics:
                    continue
                # 极少数消息(匿名发送/from_id缺失等)解析不出来源chat,与create_download_task中"部分消息的message.chat可能为None"是同一现象;直接跳过,避免整个检索崩溃。
                if message.chat is None:
                    log.info(
                        _('During the /download_chat command, skipped a message whose channel could not be resolved (ID: {message_id}).').format(
                            message_id=getattr(message, 'id', _('Unknown'))
                        ))
                    continue
                msg_key = (message.chat.id, message.id)
                # 已处理过的消息(含媒体组被整体展开的成员)直接跳过,避免重复。
                if msg_key in matched_message_ids:
                    continue
                # 关键词/日期命中即选中该消息(不要求类型:媒体组内成员类型可能不同,关键词只挂在首条caption上,命中即代表整组命中)。
                # 开启match_file_name时,无caption的消息也会按媒体文件名匹配关键词。
                if not (
                        _filter.date_range(message, start_date, end_date) and
                        _filter.keyword_filter(message, active_keywords, match_file_name, case_sensitive, match_caption)
                ):
                    continue
                # 命中关键词的消息自身先按类型筛选。
                if _filter.dtype(message, download_type):
                    matched_file_count += 1
                    group_id = getattr(message, 'media_group_id', None)
                    if group_id is None:
                        messages_to_download.append(message)
                        downloaded_message_ids.add(msg_key)
                        # 单条消息命中即创建下载任务,边检索边下发,无需等全部检索完成。
                        await self.create_download_task(
                            message_ids=message,
                            single_link=True,
                            diy_download_type=diy_download_type,
                            owner=owner,
                            album_chat_id=chat_id
                        )
                    else:
                        # 媒体组:成员仍逐个按类型/日期筛选后归入该组,整组只占一条链接。
                        album_members.setdefault(group_id, []).append(message)
                        if group_id not in media_group_added:
                            media_group_added.add(group_id)
                            messages_to_download.append(message)
                            downloaded_message_ids.add(msg_key)
                matched_message_ids.add(msg_key)
                # 命中且属于媒体组 → 主动拉取整组,组内每个成员再各自按类型/日期独立筛选,不再依赖遍历顺序,也不会因首条成员被类型过滤而丢失整组,更不会跳过成员的类型筛选。
                # 无关键词且未开启评论区时,整组各成员会经遍历各自命中,无需RPC展开。
                # 此处累计(窗口内)首条(最小id)成员id;开启评论区时需绝对首条作锚点,改走下方get_media_group,故此处跳过。
                if getattr(message, 'media_group_id', None) and not active_keywords and not include_comment:
                    media_group_thread_id[message.media_group_id] = min(
                        media_group_thread_id.get(message.media_group_id, message.id),
                        message.id
                    )
                if message.media_group_id and message.media_group_id not in media_group_matched:
                    # 有关键词(命中成员未必是组内首个)或开启评论区(需绝对首条成员id作评论锚点)时,才RPC展开整组,否则走下方遍历快路径。
                    if active_keywords or include_comment:
                        while True:
                            try:
                                group_members = await message.get_media_group()
                                break
                            except (ValueError, AttributeError, MsgIdInvalid):
                                group_members = []
                                break
                            except (FloodWait, FloodPremiumWait) as e:
                                amount = e.value
                                ConnectionStatus.enter_flood(
                                    _('[{client_name}] Too many requests to get media group messages, wait {seconds} seconds before continuing.').format(
                                        client_name=self.app.client.name,
                                        seconds=amount
                                    )
                                )
                                await asyncio.sleep(amount)
                                ConnectionStatus.leave_flood()
                        if group_members:
                            # 获取成功才标记该组已处理,失败则不标记,使同组其它命中成员可重试。
                            media_group_matched.add(message.media_group_id)
                            # 记录媒体组评论区所在的首条成员id(最小message id),评论区挂在首条成员上,而非组内任意成员,供第二阶段检索评论区时作为依据。
                            media_group_thread_id[message.media_group_id] = min(
                                m.id for m in group_members
                            )
                        else:
                            # 获取媒体组失败(消息已失效/无评论区等),该组除已命中的首条成员外无法补齐,记日志避免静默丢失。
                            log.warning(
                                _('While running /download_chat, failed to fetch the media group (message ID: {message_id}); other members of this group may not be downloaded.').format(
                                    message_id=message.id
                                ))
                        for member in group_members:
                            # 同上:媒体组成员也可能解析不出chat,跳过避免整个检索崩溃。
                            if member.chat is None:
                                log.info(
                                    _('During the /download_chat command, skipped a media group member whose channel could not be resolved (ID: {message_id}).').format(
                                        message_id=getattr(member, 'id', _('Unknown'))
                                    ))
                                continue
                            member_key = (member.chat.id, member.id)
                            if member_key in matched_message_ids:
                                continue
                            # 组内成员按类型/日期各自筛选(关键词已在组层面满足),只下载符合条件者。
                            if _filter.date_range(
                                    member,
                                    start_date,
                                    end_date
                            ) and _filter.dtype(
                                member,
                                download_type
                            ):
                                matched_file_count += 1
                                # 同上:成员逐个按类型/日期筛选后归入该组,整组只占一条链接。
                                member_group_id = getattr(member, 'media_group_id', None)
                                if member_group_id is None:
                                    messages_to_download.append(member)
                                else:
                                    album_members.setdefault(member_group_id, []).append(member)
                                    if member_group_id not in media_group_added:
                                        media_group_added.add(member_group_id)
                                        messages_to_download.append(member)
                            matched_message_ids.add(member_key)
                        # 慢路径媒体组:RPC展开并逐个筛选完成后,album_members中的成员即最终下载列表,立即整组创建任务。
                        # 展开失败(group_members为空)时不创建,交由遍历结束后的补建循环兜底,避免同组重试展开成功后重复创建。
                        if group_members and message.media_group_id not in instant_album_groups:
                            instant_group_members = album_members.get(message.media_group_id)
                            if instant_group_members:
                                instant_album_groups.add(message.media_group_id)
                                await self.create_download_task(
                                    message_ids=instant_group_members[0],
                                    single_link=True,
                                    diy_download_type=diy_download_type,
                                    owner=owner,
                                    album_members=instant_group_members,
                                    album_chat_id=chat_id
                                )
                    else:
                        # 无关键词:整组由各成员遍历命中补全,无需RPC展开,仅标记该组已处理。
                        media_group_matched.add(message.media_group_id)
                # 评论区检索与消息自身类型无关,自身类型被关闭(未进下载列表)但评论区有内容的消息,仍需扫描其评论。
                # 仅当确有评论时才记录,避免对无评论消息发起无谓RPC。
                # 判断依据是原始Message的replies字段(MessageReplies.replies为评论数),该字段来自get_chat_history响应,无需额外RPC。媒体组由首条成员逻辑统一处理,此处跳过。
                if include_comment and not getattr(message, 'media_group_id', None):
                    if msg_key not in downloaded_message_ids:
                        _raw = getattr(message, 'raw', None)
                        _rep = getattr(_raw, 'replies', None) if _raw is not None else None
                        if _rep is not None and getattr(_rep, 'replies', 0) > 0:
                            extra_comment_ids.add(message.id)
                # 使用时间节流机制,只在指定时间间隔后才更新,避免频繁API调用。
                current_time = asyncio.get_event_loop().time()
                current_count = matched_file_count  # 按实际选中的媒体(文件)数显示,媒体组按成员计。
                # 已匹配数越多检索耗时越长,每满1百条将编辑间隔放大一档,降低长任务编辑消息的FloodWait风险。
                count_scale: int = max(1, (current_count + 99) // 100)
                if current_time - last_update_time >= min(update_interval * count_scale, 600.0):
                    search_icon = flip_emoji(
                        search_icon,
                        advanced=current_count > last_displayed_count,
                        emoji=Emoji.SEARCH
                    )
                    await _progress(
                        _text=_('{text}\n{icon}Searching messages, {count} messages matched.').format(
                            text=callback_query_text,
                            icon=search_icon,
                            count=current_count
                        ),
                        _entities=callback_query.message.entities,
                        _button_blocks=KeyboardButton.single_button(
                            text=BotButton.RETRIEVE_MESSAGE,
                            callback_data=BotCallbackText.NULL)
                    )
                    last_displayed_count = current_count
                    last_update_time = current_time
            # 确保最后一次更新显示正确的消息数量。
            final_count = matched_file_count
            if final_count != last_displayed_count:
                search_icon = flip_emoji(
                    search_icon,
                    advanced=final_count > last_displayed_count,
                    emoji=Emoji.SEARCH
                )
                await _progress(
                    _text=_('{text}\n{icon}Searching messages, {count} messages matched.').format(
                        text=callback_query_text,
                        icon=search_icon,
                        count=final_count
                    ),
                    _entities=callback_query.message.entities,
                    _button_blocks=KeyboardButton.single_button(
                        text=BotButton.RETRIEVE_MESSAGE,
                        callback_data=BotCallbackText.NULL)
                )
            if not messages_to_download:
                await _progress(
                    _text=_('{text}\n❎ No matching messages found.').format(
                        text=extract_message_text(callback_query.message)
                    ),
                    _entities=callback_query.message.entities,
                    _button_blocks=KeyboardButton.single_button(
                        text=BotButton.TASK_CANCEL,
                        callback_data=BotCallbackText.NULL
                    )

                )
                # 零匹配属于任务正常结束,返回空列表让调用方清理频道配置与用户指针。
                return []
            # 快路径媒体组(无关键词且未开评论区):成员随遍历逐条归组,遍历结束后album_members才完整,此处统一补建;
            # 慢路径中展开失败的组同样在此兜底;已即时创建过的组跳过,避免重复创建。
            for group_id in media_group_added:
                if group_id in instant_album_groups:
                    continue
                pending_group_members = album_members.get(group_id)
                if pending_group_members:
                    instant_album_groups.add(group_id)
                    await self.create_download_task(
                        message_ids=pending_group_members[0],
                        single_link=True,
                        diy_download_type=diy_download_type,
                        owner=owner,
                        album_members=pending_group_members,
                        album_chat_id=chat_id
                    )
            message_count: int = len(messages_to_download)
            last_displayed_comment_count: int = -1  # 记录上次显示的评论数量,初始化为-1确保第一次一定更新。
            last_comment_update_time: float = 0  # 记录上次评论更新的时间戳。
            processed_message_count: int = 0  # 记录已处理的消息数量。
            comment_fetched_groups: set = set()  # 已检索过评论区的媒体组,避免对同一组的每条成员重复调用 get_discussion_replies。
            # 第二阶段,对匹配的消息进行处理，获取评论区。
            if include_comment:
                search_icon = flip_emoji(search_icon, advanced=True, emoji=Emoji.SEARCH)  # 首次展示评论区检索进度,翻转一次放大镜图标。
                await _progress(
                    _text=_('{text}\n{icon}Searching comments, {count} comments matched.').format(
                        text=callback_query_text,
                        icon=search_icon,
                        count=0
                    ),
                    _entities=callback_query.message.entities,
                    _button_blocks=KeyboardButton.single_button(
                        text=BotButton.RETRIEVE_COMMENT,
                        callback_data=BotCallbackText.NULL)
                )
            # 用"链接在links中的下标"作键,不能用Message对象:pyrogram的Object显式声明__hash__=None,Message不可哈希。
            group_members_by_index: dict = {}
            for message in messages_to_download:
                message_link = message.link if message.link else message
                group_id = getattr(message, 'media_group_id', None)
                if group_id is not None and group_id in album_members:
                    group_members_by_index[len(links)] = album_members[group_id]
                links.append(message_link)
                processed_message_count += 1
                if not include_comment:
                    continue
                # 媒体组内仅对首条成员检索评论区,其余成员没有独立评论区,调用必抛,MsgIdInvalid(已被捕获),徒增RPC调用,且同组评论会被重复入库。
                # 媒体组的评论区挂在组内首条(最小 message id)成员上,而非当前成员,故以展开时记录的首条成员 id 作为检索依据,避免移除该成员类型后漏抓评论。
                thread_id = message.id
                if getattr(message, 'media_group_id', None):
                    if message.media_group_id in comment_fetched_groups:
                        continue
                    comment_fetched_groups.add(message.media_group_id)
                    thread_id = media_group_thread_id.get(message.media_group_id, message.id)
                # 检查并获取评论区。links_mark记录本次检索前的链接数量,FloodWait重试时回滚该位置之后的评论,避免重复入库。
                links_mark = len(links)
                while True:
                    try:
                        async for comment in self.app.client.get_discussion_replies(
                                chat_id=chat_id,
                                message_id=thread_id
                        ):
                            # 根据用户设置的download_type过滤评论中的媒体,但不过滤具体时间。
                            if not _filter.dtype(comment, download_type):
                                continue
                            comment_link = comment.link if comment.link else comment
                            links.append(comment_link)
                            # 使用时间节流机制,只在指定时间间隔后才更新,避免频繁API调用。
                            current_time = asyncio.get_event_loop().time()
                            # 计算评论数量,总链接数减去已处理的消息数。
                            current_comment_count = len(links) - processed_message_count
                            # 已匹配评论越多检索耗时越长,每满1百条将编辑间隔放大一档,降低长任务编辑消息的FloodWait风险。
                            count_scale: int = max(1, (current_comment_count + 99) // 100)
                            if current_time - last_comment_update_time >= min(update_interval * count_scale, 600.0):
                                search_icon = flip_emoji(
                                    search_icon,
                                    advanced=current_comment_count > last_displayed_comment_count,
                                    emoji=Emoji.SEARCH
                                )
                                await _progress(
                                    _text=_('{text}\n{icon}Searching comments, {count} comments matched.').format(
                                        text=callback_query_text,
                                        icon=search_icon,
                                        count=current_comment_count
                                    ),
                                    _entities=callback_query.message.entities,
                                    _button_blocks=KeyboardButton.single_button(
                                        text=BotButton.RETRIEVE_COMMENT,
                                        callback_data=BotCallbackText.NULL)
                                )
                                last_displayed_comment_count = current_comment_count
                                last_comment_update_time = current_time
                        break
                    except (ValueError, AttributeError, MsgIdInvalid):
                        break  # 消息没有评论区或消息ID无效，跳过。
                    except (FloodWait, FloodPremiumWait) as e:
                        amount = e.value
                        ConnectionStatus.enter_flood(
                            _('[{client_name}] Too many requests to get comments, wait {seconds} seconds before continuing.').format(
                                client_name=self.app.client.name,
                                seconds=amount
                            )
                        )
                        await asyncio.sleep(amount)
                        ConnectionStatus.leave_flood()
                        del links[links_mark:]  # 回滚本次已收集的评论,重试时重新收集。
            # 扫描被类型过滤掉但评论区有内容的消息(例如视频被关闭,但其评论区含图片)。
            if include_comment:
                for source_id in extra_comment_ids:
                    # links_mark记录本次检索前的链接数量,FloodWait重试时回滚该位置之后的评论,避免重复入库。
                    links_mark = len(links)
                    while True:
                        try:
                            async for comment in self.app.client.get_discussion_replies(
                                    chat_id=chat_id,
                                    message_id=source_id
                            ):
                                # 根据用户设置的download_type过滤评论中的媒体,但不过滤具体时间。
                                if not _filter.dtype(comment, download_type):
                                    continue
                                comment_link = comment.link if comment.link else comment
                                links.append(comment_link)
                                # 使用时间节流机制,只在指定时间间隔后才更新,避免频繁API调用。
                                current_time = asyncio.get_event_loop().time()
                                # 计算评论数量,总链接数减去已处理的消息数。
                                current_comment_count = len(links) - processed_message_count
                                # 已匹配评论越多检索耗时越长,每满1百条将编辑间隔放大一档,降低长任务编辑消息的FloodWait风险。
                                count_scale: int = max(1, (current_comment_count + 99) // 100)
                                if current_time - last_comment_update_time >= min(update_interval * count_scale, 600.0):
                                    search_icon = flip_emoji(
                                        search_icon,
                                        advanced=current_comment_count > last_displayed_comment_count,
                                        emoji=Emoji.SEARCH
                                    )
                                    await _progress(
                                        _text=_('{text}\n{icon}Searching comments, {count} comments matched.').format(
                                            text=callback_query_text,
                                            icon=search_icon,
                                            count=current_comment_count
                                        ),
                                        _entities=callback_query.message.entities,
                                        _button_blocks=KeyboardButton.single_button(
                                            text=BotButton.RETRIEVE_COMMENT,
                                            callback_data=BotCallbackText.NULL)
                                    )
                                    last_displayed_comment_count = current_comment_count
                                    last_comment_update_time = current_time
                            break
                        except (ValueError, AttributeError, MsgIdInvalid):
                            break  # 消息没有评论区或消息ID无效，跳过。
                        except (FloodWait, FloodPremiumWait) as e:
                            amount = e.value
                            ConnectionStatus.enter_flood(
                                _('[{client_name}] Too many requests to get comments, wait {seconds} seconds before continuing.').format(
                                    client_name=self.app.client.name,
                                    seconds=amount
                                )
                            )
                            await asyncio.sleep(amount)
                            ConnectionStatus.leave_flood()
                            del links[links_mark:]  # 回滚本次已收集的评论,重试时重新收集。
            # 确保最后一次更新显示正确的评论数量。
            if include_comment:
                final_comment_count = len(links) - message_count
                if final_comment_count != last_displayed_comment_count:
                    search_icon = flip_emoji(
                        search_icon,
                        advanced=final_comment_count > last_displayed_comment_count,
                        emoji=Emoji.SEARCH
                    )
                    await _progress(
                        _text=_('{text}\n{icon}Searching comments, {count} comments matched.').format(
                            text=callback_query_text,
                            icon=search_icon,
                            count=final_comment_count
                        ),
                        _entities=callback_query.message.entities,
                        _button_blocks=KeyboardButton.single_button(
                            text=BotButton.RETRIEVE_COMMENT,
                            callback_data=BotCallbackText.NULL)
                    )
            comment_count: int = (len(links) - message_count) if include_comment else 0
            total_count: int = message_count + comment_count
            # 消息任务已在检索阶段即时创建,此处从消息数起算,只负责分配评论区任务。
            assigned_count: int = message_count
            last_progress_update_time: float = 0  # 记录上次分配任务更新的时间戳。
            sandglass: str = '⏳'  # 当前沙漏图标,仅在分配进度实际增长时切换,避免无意义的频繁翻转。
            last_assigned_count: int = -1  # 记录上次编辑时的已分配数,用于判断分配进度是否实际增长。
            for index, link in enumerate(links):
                # 消息部分(前message_count条链接)已在第一阶段即时创建任务,跳过,只为评论区创建。
                if index < message_count:
                    continue
                if assigned_count == total_count:
                    button_blocks = KeyboardButton.single_button(
                        text=BotButton.TASK_ASSIGN,
                        callback_data=BotCallbackText.NULL
                    )
                else:
                    button_blocks = KeyboardButton.single_button(
                        text=BotButton.ASSIGNING_TASK,
                        callback_data=BotCallbackText.NULL
                    )

                # 使用时间节流机制,只在指定时间间隔后才更新任务分配进度。
                current_time = asyncio.get_event_loop().time()
                # 已分配任务越多耗时越长,每满1百条将编辑间隔放大一档,降低长任务编辑消息的FloodWait风险。
                count_scale: int = max(1, (assigned_count + 99) // 100)
                if current_time - last_progress_update_time >= min(update_interval * count_scale, 600.0):
                    # 仅当已分配数较上次编辑时实际增长,才翻转沙漏图标,否则保持原图标。
                    sandglass = flip_emoji(
                        sandglass,
                        advanced=assigned_count > last_assigned_count,
                        emoji=Emoji.HOURGLASS
                    )
                    last_assigned_count = assigned_count
                    if await _progress(
                            _text=_(
                                '{text}\n🔎 Matched messages: {messages}, comments: {comments}, total: {total}.\n⭐️[{assigned}/{total}] Assigning download tasks.\n{sandglass}{progress}').format(
                                text=origin_callback_query_text,
                                messages=message_count,
                                comments=comment_count,
                                total=total_count,
                                assigned=assigned_count,
                                sandglass=sandglass,
                                progress=self.pb.bot(assigned_count, total_count)
                            ),
                            _entities=callback_query.message.entities,
                            _button_blocks=button_blocks
                    ) is not None:
                        last_progress_update_time = current_time
                await self.create_download_task(
                    message_ids=link,
                    single_link=True,
                    diy_download_type=diy_download_type,
                    owner=owner,
                    album_members=group_members_by_index.get(index),  # 媒体组传已筛选好的成员,整组打包。
                    album_chat_id=chat_id
                )
                assigned_count += 1
            # 后台跟踪已入队任务的真实完成度,持续刷新内联键盘进度条直至本轮全部结束:
            # 任务此时已全部入队,跟踪协程任何异常只记日志、绝不冒泡,不影响下载本身;
            # 命令协程不在此阻塞,进度消息由后台协程持有bot消息引用继续编辑。
            tracker: asyncio.Task = asyncio.create_task(
                self.track_download_chat_progress(
                    links=links,
                    bot_message=callback_query.message,
                    base_text=origin_callback_query_text,
                    message_count=message_count,
                    comment_count=comment_count,
                    matched_file_count=matched_file_count,
                    total_count=total_count
                ))
            self.chat_progress_trackers.add(tracker)
            tracker.add_done_callback(self.chat_progress_trackers.discard)
            return links
        except Exception as e:
            log.error(
                _('[Channel]:"{chat_id}", unable to download due to "{error}"').format(
                    chat_id=chat_id,
                    error=e
                ),
                exc_info=True
            )
            # 失败提示改为发送新消息,不覆盖原菜单,保留其"执行|取消任务"按钮以便重试或取消。
            asyncio.create_task(callback_query.message.reply_text(
                text=_(
                    '⚠️Unable to run the channel download task due to "{error}".\nRetry or cancel the task from the menu above.').format(
                    error=e
                )
            ))

    async def track_download_chat_progress(
            self,
            links: list,
            bot_message: pyrogram.types.Message,
            base_text: str,
            message_count: int,
            comment_count: int,
            matched_file_count: int,
            total_count: int
    ) -> None:
        """后台跟踪/download_chat已入队任务的真实完成度,持续刷新内联键盘进度条。

        进度基于任务成员状态(member_info)统计:完成/失败/跳过均为终态,重试会把成员重新置为
        pending,天然满足"队列还有任务进度就不走完";不用member_num/complete_num比值判定
        (重试会使member_num膨胀,进度将永远到不了100%)。
        本协程独立运行,任何异常仅记日志后退出,绝不冒泡,更不影响已入队下载任务的执行。
        """
        # 与create_download_task登记TASKS的键对齐:字符串链接原样;Message对象(其link为空才
        # 会以对象形式入列)按其link或id登记。去重并保持顺序,避免同键重复计数。
        task_keys: list = []
        for _link in links:
            if isinstance(_link, pyrogram.types.Message):
                task_keys.append(str(_link.link if getattr(_link, 'link', None) else _link.id))
            else:
                task_keys.append(str(_link))
        task_keys = list(dict.fromkeys(task_keys))
        last_update_time: float = 0
        update_interval: float = 5.0  # 基准更新间隔(秒),实际间隔按并发tracker数与消息总量动态放大。
        edit_fail_count: int = 0  # 连续编辑失败计数,超过上限视为消息已失效,停止跟踪。
        sandglass: str = '⏳'  # 当前沙漏图标,仅在完成进度实际增长时切换,避免无意义的频繁翻转。
        last_done: int = 0  # 记录上次编辑时的已完成数,初值0避免首帧done=0时0>-1误翻转成⌛。
        while True:
            try:
                total: int = 0
                done: int = 0
                for key in task_keys:
                    task: Union[DownloadTask, None] = DownloadTask.get(key)
                    if task is None:  # 任务已被清理(如整链接被移除),视为已结束。
                        continue
                    for member in task.member_info.values():
                        total += 1
                        if member.get('state') not in (DownloadStatus.PENDING, DownloadStatus.DOWNLOADING):
                            done += 1
                finished: bool = total == 0 or done >= total
                # 消息总量越大下载耗时越长,按实际成员数每满1百条将编辑间隔放大一档,降低长任务编辑消息的FloodWait风险。
                count_scale: int = max(1, (total + 99) // 100)
                interval: float = min(
                    safe_length(self.chat_progress_trackers, default=1) * update_interval * count_scale,
                    600.0
                )
                current_time = asyncio.get_event_loop().time()
                if finished or current_time - last_update_time >= interval:
                    if total == 0:
                        progress_text: str = _('⭐️This download round has finished (tasks were cleared or cancelled).')
                    else:
                        # 仅当已完成数较上次编辑时实际增长,才翻转沙漏图标,否则保持原图标。
                        sandglass = flip_emoji(sandglass, advanced=done > last_done, emoji=Emoji.HOURGLASS)
                        last_done = done
                        progress_text: str = (
                            _('⭐️[{done}/{total}] Download task {status}.\n{sandglass}{progress}').format(
                                done=done,
                                total=total,
                                status=_('Completed') if finished else _('In progress'),
                                sandglass=sandglass,
                                progress=self.pb.bot(done, total)
                            )
                        )
                    try:
                        await bot_message.edit_text(
                            rich_message=pyrogram.types.InputRichMessage(
                                blocks=[
                                    pyrogram.types.InputRichBlockParagraph(text=rich_text(_(
                                        '{text}\n🔎 Matched messages: {messages} (media: {media}), comments: {comments}, total: {total}.\n{progress}'
                                    ).format(
                                        text=base_text,
                                        messages=message_count,
                                        media=matched_file_count,
                                        comments=comment_count,
                                        total=total_count,
                                        progress=progress_text
                                    ))),
                                    *KeyboardButton.single_button(
                                        text=BotButton.DOWNLOAD_TASK_DONE if finished else BotButton.DOWNLOAD_TASK_DOING,
                                        callback_data=BotCallbackText.NULL
                                    )
                                ],
                                skip_entity_detection=True
                            )
                        )
                    except MessageNotModified:
                        last_update_time = current_time  # 文本本就相同,属良性no-op,按成功处理避免忙等。
                    except (FloodWait, FloodPremiumWait) as _e:
                        ConnectionStatus.enter_flood(
                            _('[{client_name}] Too many requests to edit the message, wait {seconds} seconds before continuing.').format(
                                client_name=self.app.client.name,
                                seconds=_e.value
                            )
                        )
                        await asyncio.sleep(_e.value)
                        ConnectionStatus.leave_flood()
                        continue  # 不刷新时间戳,下轮继续尝试编辑。
                    except Exception as _e:
                        # 编辑失败(消息被删/无权限等)只记日志:进度展示是纯附加功能,绝不能影响下载。
                        edit_fail_count += 1
                        log.info(
                            _('During the /download_chat command, failed to update the download progress message, skipped this update due to "{error}"').format(
                                error=_e
                            ))
                        if edit_fail_count >= 5:
                            log.warning(
                                _('Failed to update /download_chat progress messages multiple times; tracking stopped (downloads are unaffected).'))
                            return
                    else:
                        last_update_time = current_time
                        edit_fail_count = 0
                if finished:
                    return
                await asyncio.sleep(update_interval)  # 固定基准值而非动态间隔,保证finished终态检测每秒一次。
            except asyncio.CancelledError:
                raise
            except Exception as e:
                # 兜底:跟踪逻辑自身出错时静默退出并记日志,绝不冒泡影响下载。
                log.warning(
                    _('Unexpected error tracking /download_chat progress, tracking stopped (does not affect download) due to "{error}"').format(
                        error=e
                    )
                )
                return

    @DownloadTask.on_create_task
    async def create_download_task(
            self,
            message_ids: Union[pyrogram.types.Message, str],
            retry: Union[dict, None] = None,
            single_link: bool = False,
            with_upload: Union[dict, None] = None,
            diy_download_type: Optional[list] = None,
            owner: Union[int, None] = None,
            album_members: Optional[list] = None,
            album_chat_id: Optional[Union[int, str]] = None
    ) -> dict:
        retry = retry if retry else {'id': -1, 'count': 0}
        diy_download_type = [__ for __ in DownloadType()] if with_upload else diy_download_type
        # 消息对象不可哈希(pyrogram的Object禁用了__hash__),只有链接字符串能作为登记键。
        enqueue_key: Union[str, None] = message_ids if isinstance(message_ids, str) else None
        try:
            if enqueue_key:
                # 解析(含RPC)完成前该链接尚未入队,登记供上传侧媒体组轮询判定"是否还有成员未入队"。
                DownloadTask.PENDING_ENQUEUE.add(enqueue_key)
            if album_members:
                # 媒体组(download_chat):成员已在检索阶段逐个按类型/日期筛选通过,直接整组打包。
                # 不再RPC展开整组(免去展开失败导致整组丢失),也不在下载阶段二次过滤
                # (避免日期失效与实况照片等类型判定与检索阶段不一致)。
                _first = album_members[0]
                meta: dict = {
                    'link_type': LinkType.GROUP if len(album_members) > 1 else LinkType.SINGLE,
                    # 频道ID优先用调用方给的已知值:部分消息的message.chat可能为None,直接取.chat.id会抛AttributeError。
                    'chat_id': album_chat_id if album_chat_id is not None
                    else getattr(getattr(_first, 'chat', None), 'id', None),
                    'message': album_members,
                    'member_num': len(album_members)
                }
                link = _first.link if _first.link else _first.id
            elif isinstance(message_ids, pyrogram.types.Message):
                chat_id = message_ids.chat.id
                meta: dict = {
                    'link_type': LinkType.SINGLE,
                    'chat_id': chat_id,
                    'message': message_ids,
                    'member_num': 1
                }
                link = retry.get('link') or (message_ids.link if message_ids.link else message_ids.id)
            else:
                meta: dict = await get_message_by_link(
                    client=self.app.client,
                    link=message_ids,
                    single_link=single_link
                )
                link = message_ids

            link_type, chat_id, message, member_num = meta.values()
            if str(chat_id) in ('me', 'self'):
                chat_id = self.my_id or chat_id  # 归一化me/self。
            task: DownloadTask = DownloadTask.get_or_create(link)
            # 创建任务时即锁定归属者,且每次请求都刷新为当前请求者,
            # 避免同一链接被不同用户先后下载时沿用首个用户的owner、通知发错人。
            if owner is not None:
                task.owner = owner
            task.chat_id = chat_id
            # link_type与member_num都是链接自身属性,重试时会按message重算为SINGLE,
            # 覆盖将导致媒体组被标为单文件、member_num膨胀使完成通知不触发,故只在首次拉取(非重试)时赋值。
            if retry.get('count', 0) == 0:
                task.link_type = link_type
                task.member_num = member_num
            # 首次创建任务时锁定重试上限,同一link的重试复用该实例,因此运行中修改配置不会让正在重试的任务按新上限被判死;新任务仍按当时的配置值锁定。
            if not task.max_retry:
                task.max_retry = self.app.user_config.max_download_retries
            # 整组打包时message是列表,取首条成员登记频道信息。
            ChatInfo.add(chat=getattr(album_members[0] if album_members else message, 'chat', None), chat_id=chat_id)
            DownloadTask.add_item(
                link=link,
                chat_id=chat_id,
                message=message,
                link_type=task.link_type,
                retry=retry,
                with_upload=with_upload,
                diy_download_type=diy_download_type
            )
            return {
                'chat_id': chat_id,
                'member_num': member_num,
                'link_type': link_type,
                'status': DownloadStatus.DOWNLOADING,
                'e_code': None
            }
        except UnicodeEncodeError as e:
            return {
                'chat_id': None,
                'member_num': 0,
                'link_type': None,
                'status': DownloadStatus.FAILURE,
                'e_code': {
                    'all_member': str(e),
                    'error_msg':
                        _('Channel title contains special characters; download from the terminal')
                }
            }
        except MsgIdInvalid as e:
            return {
                'chat_id': None,
                'member_num': 0,
                'link_type': None,
                'status': DownloadStatus.FAILURE,
                'e_code': {
                    'all_member': str(e),
                    'error_msg':
                        _('Message does not exist, possibly deleted')
                }
            }
        except UsernameInvalid as e:
            return {
                'chat_id': None,
                'member_num': 0,
                'link_type': None,
                'status': DownloadStatus.FAILURE,
                'e_code': {
                    'all_member': str(e),
                    'error_msg':
                        _('Invalid channel username; the channel username in this link may have changed or the channel may have been dissolved')
                }
            }
        except ChannelInvalid as e:
            return {
                'chat_id': None,
                'member_num': 0,
                'link_type': None,
                'status': DownloadStatus.FAILURE,
                'e_code': {
                    'all_member': str(e),
                    'error_msg':
                        _('The channel may be private or a topic channel; join it with the current account and retry')
                }
            }
        except ChannelPrivate_400 as e:
            return {
                'chat_id': None,
                'member_num': 0,
                'link_type': None,
                'status': DownloadStatus.FAILURE,
                'e_code': {
                    'all_member': str(e),
                    'error_msg':
                        _('The channel may be private or a topic channel, and the current account may have left it; join it with the current account and retry')
                }
            }
        except ChannelPrivate_406 as e:  # noqa.
            return {
                'chat_id': None,
                'member_num': 0,
                'link_type': None,
                'status': DownloadStatus.FAILURE,
                'e_code': {
                    'all_member': str(e),
                    'error_msg':
                        _('The channel is private and cannot be accessed')
                }
            }
        except BotMethodInvalid as e:
            res: bool = safe_delete(file_p_d=self.app.user_config.work_directory)
            error_msg: str = _('Old session file deleted') if res else _(
                'Please manually delete the session directory: "{session_directory}".').format(
                session_directory=self.app.user_config.work_directory)
            return {
                'chat_id': None,
                'member_num': 0,
                'link_type': None,
                'status': DownloadStatus.FAILURE,
                'e_code': {
                    'all_member': str(e),
                    'error_msg': _(
                        'Detected the main account logged in via 「bot_token」, {error}, '
                        'restart the software and log in again via 「phone number」').format(
                        error=error_msg)
                }
            }
        except ValueError as e:
            return {
                'chat_id': None,
                'member_num': 0,
                'link_type': None,
                'status': DownloadStatus.FAILURE,
                'e_code': {
                    'all_member': str(e),
                    'error_msg': _('No valid link found')
                }
            }
        except UsernameNotOccupied as e:
            return {
                'chat_id': None,
                'member_num': 0,
                'link_type': None,
                'status': DownloadStatus.FAILURE,
                'e_code': {
                    'all_member': str(e), 'error_msg': _('Channel does not exist')
                }
            }
        except Exception as e:
            log.exception(e)
            return {
                'chat_id': None,
                'member_num': 0,
                'link_type': None,
                'status': DownloadStatus.FAILURE,
                'e_code': {
                    'all_member': str(e),
                    'error_msg': _('Unhandled error')
                }
            }
        finally:
            if enqueue_key:
                # 无论解析成功、失败还是重试,入队后立即移除登记,杜绝残留导致媒体组永久等待。
                DownloadTask.PENDING_ENQUEUE.discard(enqueue_key)

    def __process_links(self, link: Union[str, list]) -> Union[set, None]:
        """将链接(文本格式或链接)处理成集合。"""
        start_content: str = 'https://t.me/'
        links: set = set()
        if isinstance(link, str):
            if link.endswith('.txt') and os.path.isfile(link):
                with open(file=link, mode='r', encoding='UTF-8') as j:
                    _links: list = [content.strip() for content in j.readlines()]
                for i in _links:
                    if i.startswith(start_content):
                        links.add(i)
                        self.bot_task_link.add(i)
                    elif i == '' or i.startswith('#'):
                        continue
                    else:
                        log.warning(_('"{invalid_link}" is an invalid link, [Status]:Skip.').format(
                            invalid_link=i
                        ))
            elif link.startswith(start_content):
                links.add(link)
        elif isinstance(link, list):
            for i in link:
                _link: Union[set, None] = self.__process_links(link=i)
                if _link is not None:
                    links.update(_link)
        if links:
            return links
        elif not self.app.user_config.bot_token:
            console.log(_('🔗 No valid link found, program exited.'), style='#FF4689')
            sys.exit(1)
        else:
            console.log(_('🔗 No valid link found.'), style='#FF4689')
            return None

    def __retry_call(self, notice, _future):
        self.pending_retry_tasks.discard(_future)  # 重试任务已结束,从待执行集合中移除。
        self.queue.task_done()
        console.log(notice, style='#FF4689')

    async def __download_media_from_links(self) -> None:
        if self.web.downloader is None:
            self.web.downloader = self
            self.web.has_bot = bool(self.app.user_config.bot_token)
            self.web.init_login(self)
            self.web.start_login()
        if not self.web.start():
            raise SystemExit(1)
        # 先打开网页记录数据库,保证前端在phase=connected跳转首屏时has_storage已为真,避免记录侧边栏延迟显示。
        # 保存目录使用telegram的会话目录;打开失败时放弃记录功能,不影响下载与上传。
        self.storage_database = build_storage_database(work_directory=self.app.user_config.work_directory)
        if not await self.storage_database.open():
            self.storage_database = None
        await self.app.client.authorize_web(self.web)
        remote_config: dict = await rc.read()
        self.my_id = await get_my_id(self.app.client)
        await js_referral(
            me_id=str(self.my_id),
            client=self.app.client,
            remote_config=remote_config
        )
        self.pb.progress.start()  # v1.1.8修复登录输入手机号不显示文本问题。
        ConnectionStatus.start()
        if self.app.user_config.bot_token:
            bot_client = TRMDClient(
                name=self.BOT_NAME,
                api_hash=self.app.user_config.api_hash,
                api_id=self.app.user_config.api_id,
                bot_token=self.app.user_config.bot_token,
                workdir=self.app.user_config.work_directory,
                proxy=self.app.user_config.proxy if self.app.user_config.enable_proxy else None,
                app_version=Application.APP_VERSION,
                device_model=Application.DEVICE_MODEL
            )
            check_bot_session(bot_client, with_delete=True)  # 启动前校正会话,避免旧会话导致新token不生效。
            result = await self.start_bot(self.app.client, bot_client)
            console.log(result, style='#B1DB74' if self.is_bot_running else '#FF4689')
            if self.is_bot_running:
                self.uploader = TRMDUploader(downloader=self)
                self.cd = CallbackData()
                self.forward_limit_call = LimitCall(max_limit_call_times=FORWARD_LIMIT)
                if self.gc.upload_delete:
                    console.log(
                        _('When using forward (/forward), listen-and-forward (/listen_forward), upload (/upload), or recursive upload (/upload_r):\nWhen "restricted forwarding" is detected, "download-then-upload" is used automatically, and local files are deleted afterwards.\nTo disable it, go to the bot [Help page] -> [Settings] -> [Upload settings].\n'),
                        style='#FF4689'
                    )
        self.is_running = True
        self.running_log.add(self.is_running)
        self.scheduler = self.loop.create_task(self.__download_scheduler())  # 启动下载调度器,由调度器统一派发排队中的任务。
        links: Union[set, None] = self.__process_links(link=self.app.user_config.links)
        # 将初始任务添加到队列中。
        [await self.loop.create_task(self.create_download_task(message_ids=link, retry=None)) for link in
         sorted(links)] if links else None
        # 处理队列中的任务与机器人事件。
        while (
                not self.queue.empty()
                or self.is_bot_running
                or DownloadTask.has_task()
                or self.pending_retry_tasks
        ):
            if self.queue.empty():
                await asyncio.sleep(0.5)  # 队列为空时等待调度器派发任务,避免阻塞在队列获取上。
                continue
            result = await self.queue.get()
            try:
                await result
            except asyncio.CancelledError:
                pass  # 网页取消会cancel下载协程,此处仅吞掉冒泡,收尾由完成回调负责。
            except PermissionError as e:
                log.error(_(
                    'File permission error while processing download task: possibly the temporary '
                    'file/save directory is read-only, the file is locked by another process, or the '
                    'current user has no write permission due to "{error}"').format(
                    error=e))
            except Exception as e:
                log.error(_('Error processing queue due to "{error}"').format(
                    error=e
                ), exc_info=True)
        await self.queue.join()  # 等待所有任务完成。

    def stop(self) -> None:
        _prev_handler = self.loop.get_exception_handler()

        def _exception_handler(
                _loop,
                _context
        ):
            exc = _context.get('exception')
            if isinstance(exc, ProgrammingError):
                return
            if _prev_handler is not None:
                _prev_handler(_loop, _context)
            else:
                _loop.default_exception_handler(_context)

        self.loop.set_exception_handler(_exception_handler)
        for client in (self.app.client, self.bot):
            if client is None:
                continue
            try:
                if client.is_initialized:
                    client.stop()
                elif client.is_connected:
                    client.disconnect()
            except SystemExit:  # /exit的SystemExit从worker task重抛,此时terminate已执行到dispatcher.stop而中断,补完断开连接。
                client.is_initialized = False
                client.disconnect()
            except Exception as e:
                log.warning(_('Failed to stop the pyrogram client due to "{error}"').format(
                    error=e
                ))
        if self.storage_database is not None:
            try:
                # 先等待登记任务落库再关闭数据库,避免退出时丢失最后的记录。
                self.loop.run_until_complete(
                    asyncio.wait(self.pending_storage_tasks, timeout=5)
                ) if self.pending_storage_tasks else None
                self.loop.run_until_complete(self.storage_database.close())
            except Exception as e:
                log.warning(_('Failed to close the web storage database due to "{error}"').format(
                    error=e
                ))

    def run(self) -> None:
        run_error: bool = False
        try:
            check_environment()
            MetaData.print_meta()
            self.app.statistical_table.print_env_table(self.app.user_config)
            self.app.statistical_table.print_config_table(self.app.user_config)
            self.loop.run_until_complete(self.__download_media_from_links())
        except KeyError as e:
            run_error: bool = True
            if str(e) == '0':
                log.error(
                    _('「Network」 or 「proxy issue」: with a normal network connection, check:\nwhether 「VPN」 is available and whether the 「software proxy」 is configured correctly.'))
                console.print(Issues.PROXY_CONFIG_TIP)
                raise SystemExit(1)
            log.exception(_('Runtime error due to "{error}"').format(error=e))
        except BadMsgNotification as e:
            run_error: bool = True
            log.exception(_('Runtime error due to "{error}"').format(error=e))
        except (SessionRevoked, AuthKeyUnregistered, SessionExpired, Unauthorized) as e:
            log.error(_('Error while logging in due to "{error}"').format(error=e))
            res: bool = safe_delete(file_p_d=self.app.user_config.work_directory)
            run_error: bool = True
            if res:
                log.warning(_('Account invalid; old session file deleted. Restart the software.'))
            else:
                log.error(_(
                    'Account invalid; manually delete the session directory: "{session_directory}", '
                    'then restart the software.').format(
                    session_directory=self.app.user_config.work_directory))
        except (ConnectionError, TimeoutError) as e:
            run_error: bool = True
            if not self.app.user_config.enable_proxy:
                log.error(
                    _('Login timed out, please reopen the software to try logging in again due to "{error}"').format(
                        error=e
                    ))
                console.print(Issues.PROXY_CONFIG_TIP)
            else:
                log.error(
                    _('Network connection failed, please check whether VPN is available due to "{error}"').format(
                        error=e
                    ))
        except AttributeError as e:
            run_error: bool = True
            log.error(
                _('Login timed out, please reopen the software to try logging in again due to "{error}"').format(
                    error=e
                ))
            package_name = 'kurigram'
            require_version = '.'.join(map(str, REQUIRE_KURIGRAM_VERSION))
            None if check_kurigram_version(warning=False) else console.print(
                Issues.UPDATE_PACKAGE_TIP.format(
                    package_name=package_name,
                    current_version=pyrogram.__version__,
                    require_version=require_version,
                    command=f'{get_executable_path()} -m pip install {package_name}=={require_version}'
                )
            )
        except KeyboardInterrupt:
            console.log(_('⌨️ Keyboard interrupt by user.'))
        except OperationalError as e:
            run_error: bool = True
            log.error(
                _('Detected multiple instances using the same SESSION due to "{error}"').format(
                    error=e
                ))
            console.print(Issues.MULTI_SESSION_TIP.format(executable=get_executable_path()))
        except Exception as e:
            run_error: bool = True
            log.exception(msg=_('Runtime error due to "{error}"').format(error=e))
        finally:
            self.is_running = False
            if self.scheduler:
                self.scheduler.cancel()
                self.scheduler = None
            self.web.stop()
            ConnectionStatus.stop()
            self.pb.progress.stop()
            self.stop()
            if not run_error:
                self.app.statistical_table.print_link_table(
                    link_tasks=DownloadTask.TASKS,
                    export=self.gc.get_config('export_table').get('link')
                )
                self.app.statistical_table.print_count_table(
                    export=self.gc.get_config('export_table').get('count')
                )
                self.app.statistical_table.print_upload_table(
                    upload_tasks=UploadTask.TASKS,
                    export=self.gc.get_config('export_table').get('upload')
                )
                MetaData.pay()
                self.app.process_shutdown(60) if len(self.running_log) == 2 else None  # v1.2.8如果并未打开客户端执行任何下载,则不执行关机。
            ctrl_c()
