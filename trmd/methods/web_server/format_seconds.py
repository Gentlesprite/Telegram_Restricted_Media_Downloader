# coding=UTF-8
# Author:Gentlesprite
# Software:PyCharm
# File:format_seconds.py
from typing import Union

from trmd.language import _


class FormatSeconds:
    @staticmethod
    def format_seconds(seconds: Union[int, float, None]) -> str:
        """将秒数格式化为易于阅读的剩余时间。"""
        if seconds is None:
            return ''
        seconds: int = int(seconds)
        if seconds < 60:
            return _('{seconds}s').format(seconds=seconds)
        if seconds < 3600:
            return _('{minutes}m{seconds}s').format(minutes=seconds // 60, seconds=seconds % 60)
        return _('{hours}h{minutes}m{seconds}s').format(
            hours=seconds // 3600,
            minutes=seconds % 3600 // 60,
            seconds=seconds % 60
        )
