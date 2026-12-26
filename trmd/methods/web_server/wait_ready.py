# coding=UTF-8
# Author:Gentlesprite
# Software:PyCharm
# File:wait_ready.py
import pyrogram


class WaitReady:
    async def wait_ready(self) -> pyrogram.types.User:
        """等待网页授权完成并返回已登录用户,向外抛出登录过程中的致命异常。"""
        await self.state.done.wait()
        if self.state.fatal is not None:
            raise self.state.fatal
        return self.state.user
