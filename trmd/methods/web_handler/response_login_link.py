# coding=UTF-8
# Author:Gentlesprite
# Software:PyCharm
# File:response_login_link.py
from typing import Union
from urllib.parse import (
    urlparse,
    parse_qs
)

from trmd.methods.web_server import WebMethods as Web


class ResponseLoginLink:
    def _response_login_link(self) -> None:
        """处理一键登录链接:令牌有效则下发长期Cookie并重定向首页,同时记住登录态。"""
        web: Union[Web, None] = getattr(self.server, 'web', None)
        query: dict = parse_qs(urlparse(self.path).query)
        token: str = (query.get('token') or [''])[0]
        if (
                web is not None
                and web.check_session(token)
                and (web.config_guide is not None or (web.state is not None and web.state.authorized))
        ):
            self.remember_session = True  # 配置向导或Telegram已授权时允许一键登录链接下发面板会话。
        self.send_response(302)
        self.send_header('Location', '/')
        self.send_header('Content-Length', '0')
        self._response_session_cookie()
        self.end_headers()
