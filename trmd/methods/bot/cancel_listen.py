# coding=UTF-8
# Author:Gentlesprite
# Software:PyCharm
# File:cancel_listen.py
import pyrogram


class CancelListen:
    async def cancel_listen(
            self,
            client: pyrogram.Client,
            message: pyrogram.types.Message,
            link: str,
            command: str,
            from_web: bool = False
    ):
        pass
