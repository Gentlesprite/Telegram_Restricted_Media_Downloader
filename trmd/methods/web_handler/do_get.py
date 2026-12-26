# coding=UTF-8
# Author:Gentlesprite
# Software:PyCharm
# File:do_get.py
from typing import Union
from urllib.parse import urlparse

from trmd.methods.web_server import WebMethods as Web


class DoGet:
    def do_GET(self) -> None:  # noqa.
        if self.path.startswith('/trmd.mo'):
            self.response_mo()
            return
        web: Union[Web, None] = getattr(self.server, 'web', None)
        if web is not None and web.config_guide is not None:
            self.config_do_get(web)
            return
        if urlparse(self.path).path == '/login':
            self.response_login_link()
            return
        if urlparse(self.path).path == '/api/telegram/state':
            self.response_telegram_state()
            return
        if self.path.startswith('/api/'):
            # 接口需要认证;页面与静态资源放行,否则登录卡片自身无法加载。
            if self.check_auth() is False:  # noqa.
                return
            if self.path.startswith('/api/progress'):
                self.response_progress()
            elif self.path.startswith('/api/storage/disk'):
                self.response_disk_usage()
            elif self.path.startswith('/api/storage'):
                self.response_storages()
            else:
                self.send_error(404)
            return
        self.response_static()
