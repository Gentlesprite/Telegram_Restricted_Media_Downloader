# coding=UTF-8
# Author:Gentlesprite
# Software:PyCharm
# File:base.py
import asyncio
import threading

from typing import Union
from asyncio import AbstractEventLoop

import pyrogram

from http.server import ThreadingHTTPServer

from trmd.language import _
from trmd.parser import PARSE_ARGS
from trmd.enums import (
    WebMeta,
    DownloadStatus,
    WebLoginState
)
from trmd.utils import (
    get_local_ip,
    get_web_session,
    gen_random_credential
)


class WebBase:
    # 网页面板资源的目录约定。
    # templates:存放HTML页面,新增页面时需在此登记模板名称以便路由。
    # static:存放静态资源,按类型分子目录(css、js、img、fonts、vendor),
    # 页面里用相对于站点根的路径引用,如"css/style.css"。
    TEMPLATE_DIRECTORY: str = 'templates'
    STATIC_DIRECTORY: str = 'static'
    TEMPLATE_FILES: tuple = (WebMeta.INDEX_FILE,)  # 模板目录提供的页面,其余请求一律按静态资源处理。
    UNGROUPED: str = _('Ungrouped')
    REMOVE_LISTEN_TIMEOUT: int = 10  # 等待事件循环移除监听的超时时间,单位为秒。
    STORAGE_TIMEOUT: int = 3  # 等待事件循环返回网页记录的超时时间,单位为秒。
    LOGIN_START_TIMEOUT: int = 30  # 启动登录(connect/send_code)的硬超时,防止网络半开导致starting永久卡住。
    UNAVAILABLE_RETRY_INTERVAL: int = 5  # 处于unavailable时自动重连校验本地session的间隔,实现来网自愈。
    QR_WAIT_TIMEOUT: int = 120  # 单次等待扫码/换码的硬超时,防止底层网络await无超时卡死状态机。
    QR_STOP_TIMEOUT: int = 3  # 取消扫码时等待qr_task退出的超时。
    CACHE_SIZE_INTERVAL: int = 30  # 缓存目录大小的最短重算间隔,单位为秒:全盘遍历开销大,不能跟着3秒轮询跑。
    UNFINISHED_STATE: tuple = (
        DownloadStatus.PENDING,
        DownloadStatus.DOWNLOADING
    )  # 尚未出结果的消息状态。
    LOCAL_IP: str = get_local_ip()

    def __init__(self, downloader, config_guide=None):
        self.downloader = downloader  # 下载器实例,用于读取app,进度条与监听信息。
        self.config_guide = config_guide  # 配置向导业务对象,非None表示当前服务处于配置向导模式。
        self.cache_size_stamp: float = 0.0  # 上次统计缓存目录大小的时刻,用于节流。
        self.cache_size_value: int = 0  # 上次统计出的缓存目录字节数。
        self.filled_chat_ids: set = set()  # 已补全过标题的频道ID,避免重复扫描与重复回写。
        self.has_bot = bool(downloader and getattr(downloader.user_config, 'bot_token', None))  # 是否配置了机器人,决定前端是否展示上传与监听侧边栏(无机器人时只有下载可用)。  # @formatter:off
        self.credential: dict = gen_random_credential()
        self.port: int = self.get_free_port(PARSE_ARGS.port)
        self.username: str = self.credential.get(WebMeta.USERNAME)
        self.password: str = self.credential.get(WebMeta.PASSWORD)
        self.token: str = get_web_session()  # 令牌,使浏览器在软件重启后依然免密。
        self.template_directory, self.static_directory = self.get_web_directory()
        self.server: Union[ThreadingHTTPServer, None] = None
        self.thread: Union[threading.Thread, None] = None
        self.state: Union[WebLoginState, None] = None
        self.client: Union[pyrogram.Client, None] = None
        self.loop: Union[AbstractEventLoop, None] = None
        self.inputs: asyncio.Queue = asyncio.Queue()
        self.login_task: Union[asyncio.Task, None] = None
        if downloader:
            self.init_login(downloader)

    @property
    def has_storage(self) -> bool:
        """记录数据库是否可用,决定前端是否展示记录入口。

        数据库在主流程启动后打开且可能失败回退为None,故不能像has_bot那样在初始化时确定,必须实时判断。
        """
        return bool(getattr(self.downloader, 'storage_database', None))
