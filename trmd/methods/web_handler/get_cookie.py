# coding=UTF-8
# Author:Gentlesprite
# Software:PyCharm
# File:get_cookie.py
from trmd.enums import WebMeta


class GetCookie:
    def _get_cookie(self) -> str:
        """读取请求头中指定名称的Cookie。"""
        for item in self.headers.get('Cookie', '').split(';'):
            name, i, value = item.strip().partition('=')
            if name == WebMeta.COOKIE_NAME:
                return value
        return ''
