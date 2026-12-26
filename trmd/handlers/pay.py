# coding=UTF-8
# Author:Gentlesprite
# Software:PyCharm
# File:pay.py
from trmd.stdio import MetaData
from trmd.handlers.callback_context import CallbackContext
from trmd.handlers.callback_handler import CallbackHandler
from trmd.enums import BotCallbackText


class PayHandler(CallbackHandler):
    exact = (BotCallbackText.PAY,)

    async def handle(self, ctx: CallbackContext) -> None:
        downloader = ctx.downloader
        client = ctx.client
        query = ctx.query
        await downloader.send_pay_qr(
            client=client,
            chat_id=query.from_user.id
        )
        MetaData.pay()
