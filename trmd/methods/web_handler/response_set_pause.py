# coding=UTF-8
# Author:Gentlesprite
# Software:PyCharm
# File:response_set_pause.py
import json

from typing import Union

from trmd.language import _
from trmd.methods.web_server import WebMethods as Web


class ResponseSetPause:
    def _response_set_pause(self) -> None:
        """处理全局暂停/恢复的请求。"""
        web: Union[Web, None] = getattr(self.server, 'web', None)
        payload: dict = self._read_json()
        if web is None:
            body: dict = {'status': False, 'e_code': _('Web panel not ready.')}
        else:
            body: dict = web.set_pause(bool(payload.get('paused')))
        self._response_body(
            body=json.dumps(body, ensure_ascii=False).encode('UTF-8'),
            content_type='application/json; charset=utf-8'
        )
