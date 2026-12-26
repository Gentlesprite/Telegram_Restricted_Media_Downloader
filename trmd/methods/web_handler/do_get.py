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
            self._response_mo()
            return
        web: Union[Web, None] = getattr(self.server, 'web', None)
        if web is not None and web.config_guide is not None:
            self._config_do_get(web)
            return
        if urlparse(self.path).path == '/login':
            self._response_login_link()
            return
        if urlparse(self.path).path == '/api/telegram/state':
            self._response_telegram_state()
            return
        if self.path.startswith('/api/'):
            # 接口需要认证;页面与静态资源放行,否则登录卡片自身无法加载。
            if self._check_auth() is False:  # noqa.
                return
            if self.path.startswith('/api/progress'):
                self._response_progress()
            elif self.path.startswith('/api/storage/disk'):
                self._response_disk_usage()
            elif self.path.startswith('/api/storage'):
                self._response_storages()
            else:
                self.send_error(404)
            return
        self._response_static()
