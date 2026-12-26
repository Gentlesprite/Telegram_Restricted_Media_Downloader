# coding=UTF-8
# Author:Gentlesprite
# Software:PyCharm
# File:start.py
import pyrogram


class Start:
    async def start(
            self,
            client: pyrogram.Client,
            message: pyrogram.types.Message
    ):
        await self.help(client, message)
