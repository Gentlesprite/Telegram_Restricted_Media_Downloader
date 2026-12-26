# coding=UTF-8
# Author:Gentlesprite
# Software:PyCharm
# File:callback_data.py
import pyrogram

from trmd import bot as trmd_bot


class CallbackData:
    async def callback_data(self, client: pyrogram.Client, callback_query: pyrogram.types.CallbackQuery):
        data = await super().callback_data(client, callback_query)
        if data is None:
            return None
        kb = trmd_bot.KeyboardButton(callback_query)
        ctx = trmd_bot.CallbackContext(downloader=self, client=client, query=callback_query, kb=kb, data=data)
        await trmd_bot.dispatch_callback_data(ctx)
