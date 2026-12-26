# coding=UTF-8
# Author:Gentlesprite
# Software:PyCharm
# File:process_error_message.py
import pyrogram
from pyrogram.types.messages_and_media import ReplyParameters

from trmd.language import _


class ProcessErrorMessage:
    async def process_error_message(self, client: pyrogram.Client, message: pyrogram.types.Message) -> None:
        if message.from_user.id in self.keyword_handlers:
            return
        if message.from_user.id in self.auth_handlers:
            return
        if message.id in self.command_processed:
            return
        await self.help(client, message)
        await client.send_message(
            chat_id=message.from_user.id,
            reply_parameters=ReplyParameters(message_id=message.id),
            text=_('⚠️Unknown command.\nPlease check the help and retry.'),
            link_preview_options=self.LINK_PREVIEW_OPTIONS
        )
