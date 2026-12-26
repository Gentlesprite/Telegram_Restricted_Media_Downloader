# coding=UTF-8
# Author:Gentlesprite
# Software:PyCharm
# File:start.py
import pyrogram

from trmd.parser import PARSE_ARGS
from trmd.utils import is_production_environment
from trmd.enums import BotCallbackText


class Start:
    async def start(
            self,
            client: pyrogram.Client,
            message: pyrogram.types.Message
    ):
        self.last_client: pyrogram.Client = client
        self.last_message: pyrogram.types.Message = message
        if getattr(PARSE_ARGS, 'test', False) and is_production_environment():
            return None
        if self.gc.config.get(BotCallbackText.NOTICE):
            chat_id = message.from_user.id
            await super().start(client, message)
            await self.send_pay_qr(client=client, chat_id=chat_id)
