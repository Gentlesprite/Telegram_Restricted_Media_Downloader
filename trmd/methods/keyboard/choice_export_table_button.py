# coding=UTF-8
# Author:Gentlesprite
# Software:PyCharm
# File:choice_export_table_button.py
from typing import Union

import pyrogram
from pyrogram.errors.exceptions.bad_request_400 import MessageNotModified

from trmd.enums import (
    BotButton,
    BotCallbackText
)


class ChoiceExportTableButton:
    async def choice_export_table_button(
            self,
            choice: Union[BotCallbackText, str],
            table_blocks: Union[list, None] = None
    ) -> None:
        """table_blocks非空时表格与按钮同条消息;否则表格已分片发送,单独发按钮消息。"""
        export_callback_data: str = ''
        if choice == BotCallbackText.EXPORT_LINK_TABLE:
            export_callback_data = BotCallbackText.EXPORT_LINK_TABLE
        elif choice == BotCallbackText.EXPORT_COUNT_TABLE:
            export_callback_data = BotCallbackText.EXPORT_COUNT_TABLE
        elif choice == BotCallbackText.EXPORT_UPLOAD_TABLE:
            export_callback_data = BotCallbackText.EXPORT_UPLOAD_TABLE
        buttons = [
            pyrogram.types.InputRichBlockButtons(buttons=[
                pyrogram.types.RichMessageButton(
                    text=BotButton.EXPORT_TABLE,
                    callback_data=export_callback_data
                ),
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
        ]
        try:
            if table_blocks:
                await self.callback_query.message.edit_text(
                    rich_message=pyrogram.types.InputRichMessage(
                        blocks=[*table_blocks, *buttons],
                        skip_entity_detection=True
                    )
                )
                return None
            message = self.callback_query.message
            await message._client.send_rich_message(  # noqa.
                chat_id=message.chat.id,
                rich_message=pyrogram.types.InputRichMessage(
                    blocks=buttons,
                    skip_entity_detection=True
                )
            )
        except MessageNotModified:
            pass
