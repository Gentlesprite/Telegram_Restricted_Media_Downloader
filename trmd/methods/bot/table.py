# coding=UTF-8
# Author:Gentlesprite
# Software:PyCharm
# File:table.py
from typing import Union

import pyrogram

from trmd.language import _
from trmd.utils import rich_text
from trmd.enums import (
    BotButton,
    BotCallbackText
)


class Table:
    @staticmethod
    async def table(
            client: Union[pyrogram.Client, None] = None,
            message: Union[pyrogram.types.Message, None] = None
    ) -> Union[None, dict]:
        button_blocks = [
            pyrogram.types.InputRichBlockButtons(buttons=[
                pyrogram.types.RichMessageButton(
                    BotButton.LINK_TABLE,
                    callback_data=BotCallbackText.LINK_TABLE
                ),
                pyrogram.types.RichMessageButton(
                    BotButton.COUNT_TABLE,
                    callback_data=BotCallbackText.COUNT_TABLE
                )
            ]),
            pyrogram.types.InputRichBlockButtons(buttons=[
                pyrogram.types.RichMessageButton(
                    BotButton.UPLOAD_TABLE,
                    callback_data=BotCallbackText.UPLOAD_TABLE
                )
            ]),
            pyrogram.types.InputRichBlockButtons(buttons=[
                pyrogram.types.RichMessageButton(
                    BotButton.HELP_PAGE,
                    callback_data=BotCallbackText.BACK_HELP
                )
            ])
        ]
        text: str = _('📊Output 「statistics table」')
        if not all([client, message]):
            return {
                'button_blocks': button_blocks,
                'text': text
            }
        await client.send_rich_message(
            chat_id=message.from_user.id,
            rich_message=pyrogram.types.InputRichMessage(
                blocks=[
                    pyrogram.types.InputRichBlockSectionHeading(
                        text=rich_text(text),
                        size=2
                    ),
                    *button_blocks
                ],
                skip_entity_detection=True
            )
        )
