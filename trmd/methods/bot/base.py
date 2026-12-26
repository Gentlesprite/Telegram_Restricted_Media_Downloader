# coding=UTF-8
# Author:Gentlesprite
# Software:PyCharm
# File:base.py
import threading

from typing import (
    List,
    Union
)

import pyrogram
from pyrogram.types.messages_and_media import LinkPreviewOptions
from pyrogram.types.bots_and_keyboards import BotCommand

from trmd.config import GlobalConfig
from trmd.enums import (
    BotCommandText,
    BotStepText
)


class BotBase:
    BOT_NAME: str = 'TRMD_BOT'
    # 旧版kurigram(2.2.26及更早)的dispatcher没有_groups_lock,用它兜底保护自建的
    # groups写入。放在类属性而非实例属性:threading.RLock不可pickle,若进__dict__
    # 会让Bot实例无法pickle/deepcopy;类属性不随实例序列化,反序列化后仍可用,
    # 且多个Bot实例共享同一把锁,对同一dispatcher的并发写才是互斥的。
    _fallback_groups_lock = threading.RLock()
    COMMANDS: List[BotCommand] = [
        BotCommand(BotCommandText.HELP[0], BotCommandText.HELP[1].split('\n')[0]),
        BotCommand(BotCommandText.DOWNLOAD[0], BotCommandText.DOWNLOAD[1].split('\n')[0]),
        BotCommand(BotCommandText.TABLE[0], BotCommandText.TABLE[1].split('\n')[0]),
        BotCommand(BotCommandText.FORWARD[0], BotCommandText.FORWARD[1].split('\n')[0]),
        BotCommand(BotCommandText.EXIT[0], BotCommandText.EXIT[1].split('\n')[0]),
        BotCommand(BotCommandText.LISTEN_DOWNLOAD[0], BotCommandText.LISTEN_DOWNLOAD[1].split('\n')[0]),
        BotCommand(BotCommandText.LISTEN_FORWARD[0], BotCommandText.LISTEN_FORWARD[1].split('\n')[0]),
        BotCommand(BotCommandText.LISTEN_INFO[0], BotCommandText.LISTEN_INFO[1].split('\n')[0]),
        BotCommand(BotCommandText.UPLOAD[0], BotCommandText.UPLOAD[1].split('\n')[0]),
        BotCommand(BotCommandText.UPLOAD_R[0], BotCommandText.UPLOAD_R[1].split('\n')[0]),
        BotCommand(BotCommandText.DOWNLOAD_CHAT[0], BotCommandText.DOWNLOAD_CHAT[1].split('\n')[0]),
        BotCommand(BotCommandText.AUTH[0], BotCommandText.AUTH[1].split('\n')[0])
    ]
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
