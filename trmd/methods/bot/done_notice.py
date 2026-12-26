# coding=UTF-8
# Author:Gentlesprite
# Software:PyCharm
# File:done_notice.py
from typing import Union

from trmd import log
from trmd.language import _
from trmd.notice import NoticeHub
from trmd.enums import NoticeType


class DoneNotice:
    async def done_notice(
            self,
            text,
            requester: Union[int, None] = None,
            notice_type: str = NoticeType.DOWNLOAD
    ):
        # 通知不再由机器人发送消息,改为登记到通知中心,由网页面板的「通知」板块展示。
        # 谁创建的任务就归属给谁;未指定requester时回退到最近一条消息(兼容旧行为)。
        # 回退仅作兼容:一旦触发即打warning,避免「静默通知错人」难以察觉。
        owner: Union[int, None] = requester
        if owner is None:
            if self.last_message is not None:
                owner = self.last_message.from_user.id
                # 登记回退创建者的显示名,避免通知只显示数字ID。
                NoticeHub.add_owner(owner=owner, user=self.last_message.from_user)
                log.warning(
                    _('Notification has no creator, falling back to the last message sender.'))
            else:
                log.info(
                    _('Notification has no creator and no recent message; it will be pushed without a creator.'))
        NoticeHub.push(notice_type=notice_type, text=text, owner=owner)
        log.debug(_('Pushed notification, [Type]:"{notice_type}", creator:"{owner}", content:"{text}".').format(
            notice_type=notice_type,
            owner=owner,
            text=text
        ))
