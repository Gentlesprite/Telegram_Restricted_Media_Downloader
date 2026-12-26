# coding=UTF-8
# Author:Gentlesprite
# Software:PyCharm
# File:get_forward_link_from_bot.py
from typing import (
    Dict,
    Union
)

import pyrogram
from pyrogram.types.messages_and_media import ReplyParameters

from trmd.language import _
from trmd.utils import safe_index
from trmd.enums import BotCommandText


class GetForwardLinkFromBot:
    async def get_forward_link_from_bot(
            self,
            client: pyrogram.Client,
            message: pyrogram.types.Message
    ) -> Union[Dict[str, Union[list, str]], None]:

        text: str = message.text
        args: list = text.split(maxsplit=5)
        if text == '/forward':
            await self.start_command_guide(message=message, command=BotCommandText.FORWARD[0])
            return None
        try:
            start_id: int = int(safe_index(args, 3, -1))
            end_id: int = int(safe_index(args, 4, -1))
            if not await self.check_download_range(
                    start_id=start_id,
                    end_id=end_id,
                    client=client,
                    message=message):
                return None
        except Exception as e:
            await client.send_message(
                chat_id=message.from_user.id,
                reply_parameters=ReplyParameters(message_id=message.id),
                text=_('❌Command error\n{error}\nUse `/forward https://t.me/A https://t.me/B 1 100`').format(error=e)
            )
            return None
        return {
            'origin_link': args[1],
            'target_link': args[2],
            'message_range': [start_id, end_id]
        }
