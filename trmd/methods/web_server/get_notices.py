# coding=UTF-8
# Author:Gentlesprite
# Software:PyCharm
# File:get_notices.py
from trmd.notice import NoticeHub


class GetNotices:
    @staticmethod
    def get_notices() -> dict:
        """获取通知中心登记的通知,按类型分组供「通知」板块展示。"""
        return NoticeHub.snapshot()
