# coding=UTF-8
# Author:Gentlesprite
# Software:PyCharm
# File:keyword_filter_button.py
from typing import Optional

import pyrogram

from trmd.enums import (
    BotButton,
    BotCallbackText
)


class KeywordFilterButton:
    @staticmethod
    def keyword_filter_button(
            adding_keywords: Optional[list] = None,
            match_caption: bool = True,
            match_file_name: bool = False,
            case_sensitive: bool = False
    ):
        """关键词过滤设置按钮。"""
        if adding_keywords:
            keyword_buttons = [
                pyrogram.types.InputRichBlockButtons(buttons=[
                    pyrogram.types.RichMessageButton(
                        text=BotButton.INPUT_KEYWORD,
                        callback_data=BotCallbackText.NULL
                    )
                ]),
                pyrogram.types.InputRichBlockButtons(buttons=[
                    pyrogram.types.RichMessageButton(
                        text=BotButton.CONFIRM_KEYWORD,
                        callback_data=BotCallbackText.CONFIRM_KEYWORD,
                        style=pyrogram.enums.ButtonStyle.SUCCESS
                    ),
                    pyrogram.types.RichMessageButton(
                        text=BotButton.CANCEL,
                        callback_data=BotCallbackText.CANCEL_KEYWORD_INPUT,
                        style=pyrogram.enums.ButtonStyle.DANGER
                    )
                ])
            ]
        else:
            keyword_buttons = [
                pyrogram.types.InputRichBlockButtons(buttons=[
                    pyrogram.types.RichMessageButton(
                        text=BotButton.INPUT_KEYWORD,
                        callback_data=BotCallbackText.NULL
                    )
                ]),
                pyrogram.types.InputRichBlockButtons(buttons=[
                    pyrogram.types.RichMessageButton(
                        text=BotButton.RETURN,
                        callback_data=BotCallbackText.CANCEL_KEYWORD_INPUT
                    )
                ])
            ]
        keyword_buttons.insert(1, pyrogram.types.InputRichBlockButtons(buttons=[
            pyrogram.types.RichMessageButton(
                text=BotButton.MATCH_CAPTION if match_caption else BotButton.NOT_MATCH_CAPTION,
                callback_data=BotCallbackText.TOGGLE_MATCH_CAPTION
            ),
            pyrogram.types.RichMessageButton(
                text=BotButton.MATCH_FILE_NAME if match_file_name else BotButton.NOT_MATCH_FILE_NAME,
                callback_data=BotCallbackText.TOGGLE_MATCH_FILE_NAME
            )
        ]))
        keyword_buttons.insert(2, pyrogram.types.InputRichBlockButtons(buttons=[
            pyrogram.types.RichMessageButton(
                text=BotButton.CASE_SENSITIVE if case_sensitive else BotButton.NOT_CASE_SENSITIVE,
                callback_data=BotCallbackText.TOGGLE_CASE_SENSITIVE
            )
        ]))
        return keyword_buttons
