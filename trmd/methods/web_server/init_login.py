# coding=UTF-8
# Author:Gentlesprite
# Software:PyCharm
# File:init_login.py
import asyncio

from typing import Union

from trmd.enums import WebLoginState


class InitLogin:
    def init_login(self, downloader) -> None:
        """初始化网页登录状态机字段,配置向导复用Web实例时由主流程补调。"""
        self.client = downloader.client
        self.loop = downloader.loop
        self.state = WebLoginState()
        self.inputs: asyncio.Queue = asyncio.Queue()
        self.login_task: Union[asyncio.Task, None] = None
