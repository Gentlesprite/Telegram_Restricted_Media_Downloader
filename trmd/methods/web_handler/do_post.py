# coding=UTF-8
# Author:Gentlesprite
# Software:PyCharm
# File:do_post.py
from typing import Union
from urllib.parse import urlparse

from trmd.methods.web_server import WebMethods as Web


class DoPost:
    def do_POST(self) -> None:  # noqa.
        web: Union[Web, None] = getattr(self.server, 'web', None)
        if web is not None and web.config_guide is not None:
            self._config_do_post(web)
            return
        if self.path.startswith('/api/login'):
            self._response_login()  # 登录接口本身不能被认证拦截。
            return
        if self.path.startswith('/api/logout'):
            self._response_logout()  # 退出登录同样不能被认证拦截。
            return
        if urlparse(self.path).path == '/api/telegram/login':
            self._response_telegram_login()
            return
        if self._check_auth() is False:  # noqa.
            return
        if self.path.startswith('/api/listener/remove'):
            self._response_remove_listener()
        elif (self.path.startswith('/api/config/save_directory')
              or self.path.startswith('/api/config/max_tasks')
              or self.path.startswith('/api/config/max_retries')):
            self._response_set_config()
        elif self.path.startswith('/api/pause'):
            self._response_set_pause()  # 三个历史路径等价:统一入口,多项改动只落盘一次。
        elif self.path.startswith('/api/download/cancel'):
            self._response_cancel_task()
        elif self.path.startswith('/api/upload/cancel'):
            self._response_cancel_upload()
        else:
            self.send_error(404)
