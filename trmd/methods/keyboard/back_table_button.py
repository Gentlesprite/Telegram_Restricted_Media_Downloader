# coding=UTF-8
# Author:Gentlesprite
# Software:PyCharm
# File:back_table_button.py
from typing import Union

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


class BackTableButton:
    async def back_table_button(self, text: Union[str, None] = None):
        """重建统计表返回菜单,text为None时沿用当前消息正文。"""
        try:
            paragraph_text = text if text is not None else extract_message_text(self.callback_query.message)
            await self.callback_query.message.edit_text(
                rich_message=pyrogram.types.InputRichMessage(
                    blocks=[
                        pyrogram.types.InputRichBlockParagraph(
                            text=rich_text(paragraph_text)
                        ),
                        pyrogram.types.InputRichBlockButtons(buttons=[
                            pyrogram.types.RichMessageButton(
                                text=BotButton.RESELECT,
                                callback_data=BotCallbackText.BACK_TABLE
                            )
                        ]),
                        pyrogram.types.InputRichBlockButtons(buttons=[
                            pyrogram.types.RichMessageButton(
                                text=BotButton.HELP_PAGE,
                                callback_data=BotCallbackText.BACK_HELP
                            )
                        ])
                    ],
                    skip_entity_detection=True
                )
            )
        except MessageNotModified:
            pass
