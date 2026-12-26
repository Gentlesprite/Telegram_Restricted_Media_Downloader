# coding=UTF-8
# Author:Gentlesprite
# Software:PyCharm
# File:replace_body_tag.py
import re

from trmd.enums import WebMeta


class ReplaceBodyTag:
    @staticmethod
    def replace_body_tag(body: bytes, tag: bytes) -> bytes:
        """替换首页的<body>起始标签,注入认证标记与机器人标记。
        模板的<body>可能携带属性,直接按固定字符串替换会漏掉,故用正则匹配起始标签本身。"""
        return re.sub(WebMeta.BODY_TAG_PATTERN, tag, body, count=1)
