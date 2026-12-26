# coding=UTF-8
# Author:Gentlesprite
# Software:PyCharm
# File:download_chat_filter_button.py
import pyrogram

from trmd.enums import (
    BotButton,
    BotCallbackText
)


class DownloadChatFilterButton:
    @staticmethod
    def download_chat_filter_button(
            include_comment: bool,
            has_topic: bool = False
    ):
        topic_row = [
            pyrogram.types.InputRichBlockButtons(buttons=[
                pyrogram.types.RichMessageButton(
                    text=BotButton.TOPIC_SETTING,
                    callback_data=BotCallbackText.DOWNLOAD_CHAT_TOPIC_FILTER
                )
            ])
        ] if has_topic else []
        return [
            pyrogram.types.InputRichBlockButtons(buttons=[
                pyrogram.types.RichMessageButton(
                    text=BotButton.DATE_RANGE_SETTING,
                    callback_data=BotCallbackText.DOWNLOAD_CHAT_DATE_FILTER
                ),
                pyrogram.types.RichMessageButton(
                    text=BotButton.DOWNLOAD_DTYPE_SETTING,
                    callback_data=BotCallbackText.DOWNLOAD_CHAT_DTYPE_FILTER
                )
            ]),
            pyrogram.types.InputRichBlockButtons(buttons=[
                pyrogram.types.RichMessageButton(
                    text=BotButton.KEYWORD_FILTER_SETTING,
                    callback_data=BotCallbackText.DOWNLOAD_CHAT_KEYWORD_FILTER
                ),
                pyrogram.types.RichMessageButton(
                    text=BotButton.INCLUDE_COMMENT if include_comment else BotButton.EXCLUDE_COMMENT,
                    callback_data=BotCallbackText.TOGGLE_DOWNLOAD_CHAT_COMMENT
                )
            ]),
            *topic_row,
            pyrogram.types.InputRichBlockButtons(buttons=[
                pyrogram.types.RichMessageButton(
                    text=BotButton.EXECUTE_TASK,
                    callback_data=BotCallbackText.DOWNLOAD_CHAT_ID,
                    style=pyrogram.enums.ButtonStyle.SUCCESS
                ),
                pyrogram.types.RichMessageButton(
                    text=BotButton.CANCEL_TASK,
                    callback_data=BotCallbackText.DOWNLOAD_CHAT_ID_CANCEL,
                    style=pyrogram.enums.ButtonStyle.DANGER
                )
            ])
        ]
