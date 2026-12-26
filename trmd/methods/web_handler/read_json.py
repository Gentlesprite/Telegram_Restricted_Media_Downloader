# coding=UTF-8
# Author:Gentlesprite
# Software:PyCharm
# File:read_json.py
import json

from trmd import log
from trmd.language import _


class ReadJson:
    def _read_json(self) -> dict:
        """读取请求体中的JSON数据,解析失败时返回空字典。"""
        try:
            length: int = int(self.headers.get('Content-Length') or 0)
        except (TypeError, ValueError):
            return {}
        if length <= 0:
            return {}
        try:
            return json.loads(self.rfile.read(length).decode('UTF-8'))
        except Exception as e:
            log.debug(_('Failed to parse request data due to "{error}"').format(error=e))
            return {}
