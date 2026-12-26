# coding=UTF-8
# Author:Gentlesprite
# Software:PyCharm
# File:response_cancel_upload.py
import json

from typing import Union

from trmd.language import _
from trmd.methods.web_server import WebMethods as Web


class ResponseCancelUpload:
    def _response_cancel_upload(self) -> None:
        """处理取消上传任务的请求。"""
        web: Union[Web, None] = getattr(self.server, 'web', None)
        payload: dict = self._read_json()
        if web is None:
            body: dict = {'status': False, 'e_code': _('Web panel not ready.')}
        else:
            body: dict = web.cancel_upload_task(
                chat_id=payload.get('chat_id'),
                file_path=payload.get('file_path')
            )
        self._response_body(
            body=json.dumps(body, ensure_ascii=False).encode('UTF-8'),
            content_type='application/json; charset=utf-8'
        )
