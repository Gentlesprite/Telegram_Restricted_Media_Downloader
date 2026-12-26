# coding=UTF-8
# Author:Gentlesprite
# Software:PyCharm
# File:get_download_link_from_bot.py
from typing import Union

import pyrogram

from trmd import log
from trmd.language import _
from trmd.methods.bot.base import BotBase
from trmd.notice import NoticeHub
from trmd.types import DownloadTask
from trmd.enums import DownloadStatus


class GetDownloadLinkFromBot:
    async def get_download_link_from_bot(
            self,
            client: pyrogram.Client,
            message: pyrogram.types.Message,
            with_upload: Union[dict, None] = None,
            owner: Union[int, None] = None
    ):
        link_meta: Union[dict, None] = await super().get_download_link_from_bot(
            client=client,
            message=message,
            with_upload=with_upload,
            owner=owner
        )
        if link_meta is None:
            return None
        right_link: set = link_meta.get('right_link')
        invalid_link: set = link_meta.get('invalid_link')
        last_bot_message: Union[pyrogram.types.Message, None] = link_meta.get('last_bot_message')
        link_count: int = len(right_link) + len(invalid_link)
        if last_bot_message and link_count <= BotBase.MAX_BOT_NOTICE_ITEMS:  # 消息条数超过设定值时通知文案过长,编辑频繁易触发风控,此时不再通知。
            await self.safe_edit_message(
                client=client,
                message=message,
                last_message_id=last_bot_message.id,
                text=self.update_text(
                    right_link=right_link,
                    invalid_link=invalid_link
                )
            )
        elif not with_upload and link_count > BotBase.MAX_BOT_NOTICE_ITEMS:  # 仅当非下载后上传且链接确实过多时才告警;下载后上传静默由上传结果统一反馈,不算异常。
            log.info(_('Message too long, task notification cannot be shown via bot.'))
        links: Union[set, None] = self._process_links(link=list(right_link))

        if links is None:
            return None
        # 记录任务创建者:下载完成通知与「下载后上传」的后续通知都回到发令者。
        # 优先使用显式传入的owner(受限「下载后上传」场景),否则回退到消息发送者。
        requester = owner if owner is not None else message.from_user.id
        # 登记创建者显示名,网页面板的「通知」板块据此展示"谁创建的任务"。
        NoticeHub.add_owner(owner=requester, user=message.from_user)
        for link in links:
            # 预登记:覆盖"上一条已入队、下一条尚未开始解析"的循环间隙,入队后由create_download_task移除。
            DownloadTask.PENDING_ENQUEUE.add(link)
            task: dict = await self.create_download_task(
                message_ids=link,
                retry=None,
                with_upload=with_upload,
                owner=requester
            )
            dl_task = DownloadTask.get(link)
            # 同一链接可能被不同用户先后下载,任务对象在TASKS中长期缓存,
            # 必须每次请求都刷新归属者,否则会沿用首个用户导致完成通知发错人。
            if dl_task is not None:
                dl_task.owner = requester
            if isinstance(with_upload, dict) and with_upload.get('owner') is None:
                with_upload['owner'] = requester
            invalid_link.add(link) if task.get('status') == DownloadStatus.FAILURE else self.bot_task_link.add(link)
        right_link -= invalid_link
        if last_bot_message and link_count <= BotBase.MAX_BOT_NOTICE_ITEMS:
            await self.safe_edit_message(
                client=client,
                message=message,
                last_message_id=last_bot_message.id,
                text=self.update_text(
                    right_link=right_link,
                    invalid_link=invalid_link
                )
            )
