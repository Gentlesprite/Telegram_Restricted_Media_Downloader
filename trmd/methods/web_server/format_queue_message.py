# coding=UTF-8
# Author:Gentlesprite
# Software:PyCharm
# File:format_queue_message.py
from typing import Union


class FormatQueueMessage:
    def format_queue_message(self, item: dict, state: Union[str, None] = None) -> dict:
        """解析排队消息的展示信息,首次解析后缓存,避免每次轮询重复解析。"""
        meta: Union[dict, None] = item.get('meta')
        if meta is None:
            meta = self.parse_queue_message(item)
            item['meta'] = meta
        meta['state'] = str(state or '')  # 排队状态会变化,不写入缓存。
        return meta
