# coding=UTF-8
# Author:Gentlesprite
# Software:PyCharm
# File:safe_edit_message.py
import asyncio

from typing import (
    List,
    Union
)

import pyrogram
from pyrogram.errors import (
    FloodWait,
    FloodPremiumWait
)
from pyrogram.errors.exceptions.bad_request_400 import MessageNotModified

from trmd.language import _
from trmd.stdio import ConnectionStatus
from trmd.utils import rich_text


class SafeEditMessage:
    async def safe_edit_message(
            self, client: pyrogram.Client,
            message: pyrogram.types.Message,
            last_message_id: int,
            text: Union[str, List[str]],
            button_blocks: Union[list, None] = None,
            entities: Union[list, None] = None
    ) -> Union[pyrogram.types.Message, None]:
        while True:
            try:
                if isinstance(text, list):
                    last_message: pyrogram.types.Message = await self.safe_process_message(
                        client=client,
                        message=message,
                        last_message_id=last_message_id,
                        text=text,
                        button_blocks=button_blocks,
                        entities=entities
                    )
                    return last_message
                elif isinstance(text, str):
                    if button_blocks:
                        await client.edit_message_text(
                            chat_id=message.from_user.id,
                            message_id=last_message_id,
                            rich_message=pyrogram.types.InputRichMessage(
                                blocks=[
                                    pyrogram.types.InputRichBlockParagraph(text=rich_text(text)),
                                    *button_blocks
                                ],
                                skip_entity_detection=True
                            )
                        )
                    else:
                        await client.edit_message_text(
                            chat_id=message.from_user.id,
                            message_id=last_message_id,
                            text=text,
                            entities=entities,
                            link_preview_options=self.LINK_PREVIEW_OPTIONS
                        )
                    return None
            except MessageNotModified:
                return None
            except (FloodWait, FloodPremiumWait) as e:
                amount = e.value
                ConnectionStatus.enter_flood(
                    _('[{bot_name}] Too many requests to edit the message, wait {seconds} seconds before continuing.').format(
                        bot_name=self.bot.name,
                        seconds=amount
                    )
                )
                await asyncio.sleep(amount)
                ConnectionStatus.leave_flood()
            except Exception:
                raise
