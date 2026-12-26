# coding=UTF-8
# Author:Gentlesprite
# Software:PyCharm
# File:check_download_range.py
import pyrogram
from pyrogram.types.messages_and_media import ReplyParameters

from trmd.language import _


class CheckDownloadRange:
    @staticmethod
    async def check_download_range(
            start_id: int,
            end_id: int,
            client: pyrogram.Client,
            message: pyrogram.types.Message
    ) -> bool:
        if end_id != -1:
            if start_id > end_id:
                await client.send_message(
                    chat_id=message.from_user.id,
                    reply_parameters=ReplyParameters(message_id=message.id),
                    text=_('❌Start ID > end ID')
                )
                return False
        if start_id == -1 or end_id == -1:
            text: str = _('Unknown error')
            if start_id == -1:
                text: str = _('Start ID not specified')
            if end_id == -1:
                text: str = _('End ID not specified')
            if start_id == end_id:
                text: str = _('Start ID and end ID not specified')
            await client.send_message(
                chat_id=message.from_user.id,
                reply_parameters=ReplyParameters(message_id=message.id),
                text=f'❌{text}'
            )
            return False
        return True
