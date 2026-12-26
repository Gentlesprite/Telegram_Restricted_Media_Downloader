# coding=UTF-8
# Author:Gentlesprite
# Software:PyCharm
# File:response_disk_usage.py
import json

from typing import Union

from trmd.methods.web_server import WebMethods as Web


class ResponseDiskUsage:
    def _response_disk_usage(self) -> None:
        """返回下载保存目录所在磁盘空间信息的JSON。"""
        web: Union[Web, None] = getattr(self.server, 'web', None)
        data: dict = web.disk_usage() if web else {}
        self._response_body(
            body=json.dumps(data, ensure_ascii=False).encode('UTF-8'),
            content_type='application/json; charset=utf-8'
        )
