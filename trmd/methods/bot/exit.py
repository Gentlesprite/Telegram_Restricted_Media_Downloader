# coding=UTF-8
# Author:Gentlesprite
# Software:PyCharm
# File:exit.py
import pyrogram
from pyrogram.types.messages_and_media import ReplyParameters

from trmd.language import _


class Exit:
    async def exit(
            self,
            client: pyrogram.Client,
            message: pyrogram.types.Message
    ) -> None:
        last_message = await client.send_message(
            chat_id=message.from_user.id,
            text=_('🚧Exit command received.'),
            reply_parameters=ReplyParameters(message_id=message.id),
            link_preview_options=self.LINK_PREVIEW_OPTIONS
        )
        self.is_bot_running = False
        await self.safe_edit_message(
            client=client,
            message=message,
            last_message_id=last_message.id,
            text=_('✅Exited successfully.')
        )
        raise SystemExit(0)
