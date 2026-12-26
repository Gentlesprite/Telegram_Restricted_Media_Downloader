# coding=UTF-8
# Author:Gentlesprite
# Software:PyCharm
# File:get_members.py
from typing import Union

from trmd.language import _
from trmd.enums import DownloadStatus
from trmd.types import DownloadTask


class GetMembers:
    def get_members(self, task: DownloadTask) -> list:
        """获取链接下所有消息成员的展示信息。

        仍在队列中的消息可以取到原始消息,用于补全文件名与大小;
        已完成或失败的消息已被移出队列,使用登记时保存的信息。
        """
        result: list = []
        for message_id, member in list(task.member_info.items()):
            item: dict = task.items.get(message_id) or {}
            meta: dict = self.format_queue_message(item, member.get('state')) if item else {}
            result.append({
                # 队列中的消息以实时解析的meta为准,避免默认占位名称遮挡真实文件名。
                'name': meta.get('name') or member.get('name') or _('Message {message_id}').format(
                    message_id=message_id
                ),
                'size': meta.get('size') or member.get('size') or '',
                'size_byte': int(meta.get('size_byte') or member.get('size_byte') or 0),
                'date': member.get('date') or meta.get('date') or '',
                'state': item.get('status') if item else (member.get('state') or DownloadStatus.PENDING),
                'task_id': member.get('task_id'),
                'message_id': message_id,
                'note': member.get('note') or ''
            })
        return result
