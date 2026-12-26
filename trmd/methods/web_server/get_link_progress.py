# coding=UTF-8
# Author:Gentlesprite
# Software:PyCharm
# File:get_link_progress.py
from trmd import log
from trmd.language import _
from trmd.types import DownloadTask
from trmd.utils import parse_chat_id


class GetLinkProgress:
    def get_link_progress(self) -> list:
        """获取每个下载链接的进度与该链接下所有消息成员(含已完成、跳过、失败)。"""
        result: list = []
        try:
            for link, task in list(DownloadTask.TASKS.items()):
                member_num: int = int(task.member_num or 0)
                complete_num: int = int(task.complete_num or 0)
                fail_num: int = int(task.fail_num or 0)
                cancel_num: int = int(task.cancel_num or 0)
                members: list = self.get_members(task=task)
                unfinished: int = len(
                    [i for i in members if i.get('state') in self.UNFINISHED_STATE]
                )
                # 彻底失败与主动取消的成员都退出进度基数,避免进度永远到不了100%。
                base_num: int = max(member_num - fail_num - cancel_num, 0)
                result.append({
                    'link': str(link),
                    'channel': str(task.chat_id or ''),
                    'channel_name': self.format_channel(str(task.chat_id or ''), parse_chat_id(task.link)),
                    'complete': complete_num,
                    'member': member_num,
                    'failed': fail_num,
                    'cancelled': cancel_num,
                    'remaining': max(member_num - complete_num - fail_num - cancel_num, 0),
                    'queue': members,
                    'queue_total': unfinished,
                    'total': len(members),
                    'percent': round(complete_num / base_num * 100, 1) if base_num else 0.0
                })
        except Exception as e:
            log.debug(_('Error getting link progress due to "{error}"').format(error=e))
        return result
