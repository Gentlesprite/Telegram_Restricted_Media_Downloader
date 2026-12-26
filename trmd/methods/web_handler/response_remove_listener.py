# coding=UTF-8
# Author:Gentlesprite
# Software:PyCharm
# File:response_remove_listener.py
import json

from typing import Union

from trmd.language import _
from trmd.methods.web_server import WebMethods as Web


class ResponseRemoveListener:
    def _response_remove_listener(self) -> None:
        """处理移除监听下载与监听转发的请求。"""
        web: Union[Web, None] = getattr(self.server, 'web', None)
        payload: dict = self._read_json()
        if web is None:
            body: dict = {'status': False, 'e_code': _('Web panel not ready.')}
        else:
            body: dict = web.remove_listener(
                kind=str(payload.get('kind') or ''),
                link=str(payload.get('link') or '')
            )
        self._response_body(
            body=json.dumps(body, ensure_ascii=False).encode('UTF-8'),
            content_type='application/json; charset=utf-8'
        )
