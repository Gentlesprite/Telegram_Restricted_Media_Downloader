# coding=UTF-8
# Author:Gentlesprite
# Software:PyCharm
# File:response_session_cookie.py
from typing import Union

from trmd.enums import WebMeta
from trmd.methods.web_server import WebMethods as Web


class ResponseSessionCookie:
    def _response_session_cookie(self) -> None:
        """下发或清除Cookie。
        登录勾选"30天内免登录"时下发长期Cookie;退出登录时下发一个立即过期的Cookie以清除它。"""
        web: Union[Web, None] = getattr(self.server, 'web', None)
        if web is None:
            return
        if self.remember_session:
            cookie: str = (
                f'{WebMeta.COOKIE_NAME}={web.token}; '
                f'Max-Age={WebMeta.REMEMBER_COOKIE_MAX_AGE}; Path=/; HttpOnly; SameSite=Lax'
            )
        elif self.expire_session:
            # Max-Age=0 让浏览器立即丢弃该Cookie(HttpOnly 无法由前端 JS 删除)。
            cookie = f'{WebMeta.COOKIE_NAME}=; Max-Age=0; Path=/; HttpOnly; SameSite=Lax'
        else:
            return
        self.send_header('Set-Cookie', cookie)
