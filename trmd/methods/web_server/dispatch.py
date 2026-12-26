# coding=UTF-8
# Author:Gentlesprite
# Software:PyCharm
# File:dispatch.py
import asyncio


class Dispatch:
    def dispatch(self, payload: dict) -> dict:
        """把HTTP请求投递到主事件循环,避免HTTP线程持有Telegram连接。"""
        future = asyncio.run_coroutine_threadsafe(self.action(payload), self.loop)
        return future.result(timeout=70)
