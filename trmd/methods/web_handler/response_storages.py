# coding=UTF-8
# Author:Gentlesprite
# Software:PyCharm
# File:response_storages.py
import json

from typing import Union
from urllib.parse import (
    urlparse,
    parse_qs
)

from trmd.methods.web_server import WebMethods as Web


class ResponseStorages:
    def _response_storages(self) -> None:
        """返回网页下载/上传存储的JSON,读取时实时校验文件是否存在,不存在的条目直接丢弃。

        返回该类型的全部记录;分页与按频道分组由前端完成。
        """
        web: Union[Web, None] = getattr(self.server, 'web', None)
        query: dict = parse_qs(urlparse(self.path).query)
        storage_type: str = (query.get('type') or [''])[0]
        storages: list = web.get_storage(storage_type=storage_type) if web else []
        self._response_body(
            body=json.dumps({'storage': storages}, ensure_ascii=False).encode('UTF-8'),
            content_type='application/json; charset=utf-8'
        )
