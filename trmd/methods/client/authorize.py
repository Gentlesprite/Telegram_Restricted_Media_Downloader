# coding=UTF-8
# Author:Gentlesprite
# Software:PyCharm
# File:authorize.py
import pyrogram


class Authorize:
    async def authorize(self) -> pyrogram.types.User:
        if self.bot_token:
            return await self.sign_in_bot(self.bot_token)
