# coding=UTF-8
# Author:Gentlesprite
# Software:PyCharm
# File:restrict_forward_button.py
import pyrogram

from trmd.enums import (
    BotButton,
    BotCallbackText
)


class RestrictForwardButton:
    @staticmethod
    def restrict_forward_button():
        return [
            pyrogram.types.InputRichBlockButtons(buttons=[
                pyrogram.types.RichMessageButton(
                    BotButton.DOWNLOAD,
                    callback_data=BotCallbackText.DOWNLOAD
                ),
                pyrogram.types.RichMessageButton(
                    BotButton.DOWNLOAD_UPLOAD,
                    callback_data=BotCallbackText.DOWNLOAD_UPLOAD
                )
            ])
        ]
