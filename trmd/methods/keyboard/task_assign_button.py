# coding=UTF-8
# Author:Gentlesprite
# Software:PyCharm
# File:task_assign_button.py
import pyrogram
from pyrogram.errors.exceptions.bad_request_400 import MessageNotModified

from trmd.utils import (
    rich_text,
    extract_message_text
)
from trmd.enums import (
    BotButton,
    BotCallbackText
)


class TaskAssignButton:
    async def task_assign_button(self):
        try:
            await self.callback_query.message.edit_text(
                rich_message=pyrogram.types.InputRichMessage(
                    blocks=[
                        pyrogram.types.InputRichBlockParagraph(
                            text=rich_text(extract_message_text(self.callback_query.message))
                        ),
                        pyrogram.types.InputRichBlockButtons(buttons=[
                            pyrogram.types.RichMessageButton(
                                text=BotButton.TASK_ASSIGN,
                                callback_data=BotCallbackText.NULL
                            )
                        ])
                    ],
                    skip_entity_detection=True
                )
            )
        except MessageNotModified:
            pass
