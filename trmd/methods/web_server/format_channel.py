# coding=UTF-8
# Author:Gentlesprite
# Software:PyCharm
# File:format_channel.py
from trmd.utils import ChatInfo
from trmd.methods.web_server.base import WebBase


class FormatChannel:
    @staticmethod
    def format_channel(channel: str, display: str = '') -> str:
        """格式化频道的显示名称,有标题时显示为"标题(显示值)"。

        channel为标题缓存键(下载流程以小写口径写入缓存),display为括号内的显示值,
        默认同channel;传入时用于保留链接中的原始大小写,与网页面板存储记录一致。
        """
        if not channel or channel == WebBase.UNGROUPED:
            return WebBase.UNGROUPED
        title: str = ChatInfo.get(channel)
        _display: str = display or channel
        return f'{title}({_display})' if title else _display
