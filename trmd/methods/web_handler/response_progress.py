# coding=UTF-8
# Author:Gentlesprite
# Software:PyCharm
# File:response_progress.py
import json

from typing import Union
from urllib.parse import (
    urlparse,
    parse_qs
)

from trmd.methods.web_server import WebMethods as Web


class ResponseProgress:
    def _response_progress(self) -> None:
        """返回进度数据的JSON。"""
        web: Union[Web, None] = getattr(self.server, 'web', None)
        query: dict = parse_qs(urlparse(self.path).query)
        section: str = (query.get('section') or [''])[0]
        data: dict = web.snapshot(section=section) if web else {}
        self._response_body(
            body=json.dumps(data, ensure_ascii=False).encode('UTF-8'),
            content_type='application/json; charset=utf-8'
        )
