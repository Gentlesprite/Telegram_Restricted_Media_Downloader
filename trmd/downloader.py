# coding=UTF-8
# Author:Gentlesprite
# Software:PyCharm
# Time:2023-10-03 01:00:03
# File:downloader.py
import asyncio

from typing import Set, Union

from trmd.web import Web
from trmd.types.application import Application
from trmd.bot import Bot
from trmd.handlers import CallbackData
from trmd.uploader import TRMDUploader
from trmd.methods.download import DownloadMethods
from trmd.methods.upload import UploadMethods
from trmd.methods.forward import ForwardMethods
from trmd.methods.listen import ListenMethods
from trmd.stdio import ProgressBar
from trmd.utils import LimitCall
from trmd.storage import StorageDatabase


class TRMDDownloader(DownloadMethods, UploadMethods, ForwardMethods, ListenMethods, Bot, Application):

    def __init__(self):
        super().__init__()
        Application.__init__(self)
        # v2.2.1 修复Python 3.14起get_event_loop不再隐式创建导致抛出RuntimeError的问题。
        self.loop: asyncio.AbstractEventLoop = asyncio.new_event_loop()
        asyncio.set_event_loop(self.loop)
        self.event: asyncio.Event = asyncio.Event()
        self.pause_event: asyncio.Event = asyncio.Event()  # 全局暂停事件,暂停时clear,恢复时set。
        self.queue: asyncio.Queue = asyncio.Queue()
        self.scheduler: Union[asyncio.Task, None] = None  # 下载调度器。
        self.pending_retry_tasks: Set[asyncio.Task] = set()  # 待执行的重试任务,避免主循环在重试重新入队前提前退出。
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
        self.web: Web = getattr(self.user_config, 'config_web', None) or Web(self)
        self.storage_database: Union[StorageDatabase, None] = None  # 网页存储数据库,保存下载与上传。
        self.pending_storage_tasks: Set[asyncio.Task] = set()  # 待落库的存储任务,退出前统一等待,避免丢失最后的存储。
        self.chat_progress_trackers: Set[asyncio.Task] = set()  # /download_chat后台进度跟踪协程,事件循环对task仅持弱引用,显式保存防中途回收。
