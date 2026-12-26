# coding=UTF-8
# Author:Gentlesprite
# Software:PyCharm
# File:handle_forwarded_media.py
import pyrogram

from trmd import log
from trmd.language import _
from trmd.notice import NoticeHub
from trmd.enums import (
    DownloadType,
    DownloadStatus
)


class HandleForwardedMedia:
    async def handle_forwarded_media(
            self,
            user_client: pyrogram.Client,
            user_message: pyrogram.types.Message
    ):
        chat_id = user_message.from_user.id
        message_id = user_message.id
        # 登记创建者显示名,网页面板的「通知」板块据此展示"谁创建的任务"。
        NoticeHub.add_owner(owner=chat_id, user=user_message.from_user)
        origin_message = user_message.forward_origin
        origin_message_id = getattr(origin_message, 'message_id', None)
        origin_chat = getattr(origin_message, 'chat', None) or getattr(origin_message, 'sender_chat', None)
        origin_date = getattr(origin_message, 'date', None)
        if origin_message_id is not None:
            user_message.id = origin_message_id  # 用源消息id替换私聊转发id,使去重键与文件名基于源消息。
        if origin_chat is not None:
            user_message.chat = origin_chat  # 用源频道替换私聊框,使链接与%CHAT_NAME%等占位符指向源频道。
        if origin_date is not None:
            user_message.date = origin_date  # 用源消息发送时间替换转发时间,使网页面板日期列显示原发送时间。
        link = user_message.link or message_id
        last_message = await self.bot.send_message(
            chat_id=chat_id,
            text=_('🔄Processing forwarded content `{link}`...').format(link=link)
        )
        try:
            task = await self.create_download_task(
                message_ids=user_message,
                diy_download_type=[__ for __ in DownloadType()],
                single_link=True,
                owner=user_message.from_user.id
            )
            if task.get('status') == DownloadStatus.DOWNLOADING:
                await last_message.edit_text(text=_('✅Download task `{link}` created.').format(
                    link=link
                ))
            else:
                error_msg = task.get('e_code', {}).get('error_msg', _('Unknown error.'))
                await last_message.edit_text(
                    text=_('❌Unable to create download task `{link}`\n{error}').format(
                        link=link,
                        error=error_msg
                    ))
        except Exception as e:
            log.error(_('Failed to get the original message due to "{error}"').format(
                error=e))
            await last_message.edit_text(text=_('❌Unable to create download task `{link}`\n{error}').format(
                link=link,
                error=e
            ))
