# coding=UTF-8
# Author:Gentlesprite
# Software:PyCharm
# File:callback_data.py
import pyrogram

from trmd.methods.keyboard import KeyboardMethods
from trmd.handlers import (
    CallbackContext,
    dispatch_callback_data
)


class CallbackData:
    async def callback_data(self, client: pyrogram.Client, callback_query: pyrogram.types.CallbackQuery):
        data = await super().callback_data(client, callback_query)
        if data is None:
            return None
        kb = KeyboardMethods(callback_query)
        ctx = CallbackContext(downloader=self, client=client, query=callback_query, kb=kb, data=data)
        await dispatch_callback_data(ctx)
