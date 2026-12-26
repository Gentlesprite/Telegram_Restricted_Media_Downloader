# coding=UTF-8
# Author:Gentlesprite
# Software:PyCharm
# File:base.py
import pyrogram


class KeyboardBase:
    def __init__(self, callback_query: pyrogram.types.CallbackQuery):
        self.callback_query = callback_query
