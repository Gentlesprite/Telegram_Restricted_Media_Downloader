# coding=UTF-8
# Author:Gentlesprite
# Software:PyCharm
# File:safe_process_message.py
from typing import Union

import pyrogram
from pyrogram.types.messages_and_media import ReplyParameters

from trmd.utils import rich_text
from trmd.methods.bot.base import BotBase


class SafeProcessMessage:
    @staticmethod
    async def safe_process_message(
            client: pyrogram.Client,
            message: pyrogram.types.Message,
            text: list, last_message_id: int = -1,
            button_blocks: Union[list, None] = None,
            requester: Union[int, None] = None,
            entities: Union[list, None] = None
    ) -> pyrogram.types.Message:
        chat_id = requester if requester is not None else message.from_user.id
        if len(text) == 1 and last_message_id != -1:
            if button_blocks:
                blocks = [pyrogram.types.InputRichBlockParagraph(text=rich_text(text[0])), *button_blocks]
                last_bot_message = await client.edit_message_text(
                    chat_id=chat_id,
                    message_id=last_message_id,
                    rich_message=pyrogram.types.InputRichMessage(
                        blocks=blocks,
                        skip_entity_detection=True
                    )
                )
            else:
                last_bot_message = await client.edit_message_text(
                    chat_id=chat_id,
                    message_id=last_message_id,
                    text=text[0],
                    entities=entities,
                    link_preview_options=BotBase.LINK_PREVIEW_OPTIONS
                )
            return last_bot_message

        last_bot_messages: list = []
        for t in text:
            last_bot_message: pyrogram.types.Message = await client.send_message(
                chat_id=chat_id,
                reply_parameters=ReplyParameters(message_id=message.id),
                text=t,
                link_preview_options=BotBase.LINK_PREVIEW_OPTIONS
            )
            if last_bot_message not in last_bot_messages:
                last_bot_messages.append(last_bot_message)
        return last_bot_messages[-1]
