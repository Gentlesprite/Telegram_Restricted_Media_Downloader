# coding=UTF-8
# Author:Gentlesprite
# Software:PyCharm
# File:filter_date_range_button.py
import pyrogram

from trmd.enums import (
    BotButton,
    BotCallbackText
)


class FilterDateRangeButton:
    @staticmethod
    def filter_date_range_button():
        return [
            pyrogram.types.InputRichBlockButtons(buttons=[
                pyrogram.types.RichMessageButton(
                    text=BotButton.SELECT_START_DATE,
                    callback_data=BotCallbackText.FILTER_START_DATE
                ),
                pyrogram.types.RichMessageButton(
                    text=BotButton.SELECT_END_DATE,
                    callback_data=BotCallbackText.FILTER_END_DATE
                )
            ]),
            pyrogram.types.InputRichBlockButtons(buttons=[
                pyrogram.types.RichMessageButton(
                    text=BotButton.RETURN,
                    callback_data=BotCallbackText.DOWNLOAD_CHAT_FILTER
                )
            ])
        ]
