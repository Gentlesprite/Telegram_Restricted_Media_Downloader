# coding=UTF-8
# Author:Gentlesprite
# Software:PyCharm
# File:response_set_config.py
import json

from typing import Union

from trmd.language import _
from trmd.methods.web_server import WebMethods as Web


class ResponseSetConfig:
    def _response_set_config(self) -> None:
        """处理网页面板修改配置的请求。

        save_directory / max_tasks / max_retries三个历史路径在这里等价:一次性读取请求体中的全部字段交由Web.set_config处理,多项改动因此只会写一次配置文件。
        """
        web: Union[Web, None] = getattr(self.server, 'web', None)
        payload: dict = self._read_json()
        if web is None:
            body: dict = {'status': False, 'e_code': _('Web panel not ready.')}
        else:
            body: dict = web.set_config(
                directory=payload.get('save_directory'),
                max_tasks=payload.get('max_tasks'),
                max_retries=payload.get('max_retries'),
                confirm_directory=bool(payload.get('confirm_directory'))
            )
        self._response_body(
            body=json.dumps(body, ensure_ascii=False).encode('UTF-8'),
            content_type='application/json; charset=utf-8'
        )
