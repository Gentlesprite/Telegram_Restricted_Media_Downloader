# coding=UTF-8
# Author:Gentlesprite
# Software:PyCharm
# File:single_button.py
import pyrogram


class SingleButton:
    @staticmethod
    def single_button(text: str, callback_data: str):
        return [
            pyrogram.types.InputRichBlockButtons(buttons=[
                pyrogram.types.RichMessageButton(
                    text=text,
                    callback_data=callback_data
                )
            ])
        ]
