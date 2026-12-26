# coding=UTF-8
# Author:Gentlesprite
# Software:PyCharm
# File:response_logout.py
import json

from typing import Union

from trmd.methods.web_server import WebMethods as Web


class ResponseLogout:
    def _response_logout(self) -> None:
        """退出登录:轮换令牌使所有已下发的Cookie失效,并清除本浏览器的Cookie。"""
        web: Union[Web, None] = getattr(self.server, 'web', None)
        if web is not None:
            web.logout()
        self.expire_session = True
        self._response_body(
            body=json.dumps({'status': True}, ensure_ascii=False).encode('UTF-8'),
            content_type='application/json; charset=utf-8'
        )
