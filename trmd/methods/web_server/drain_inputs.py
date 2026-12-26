# coding=UTF-8
# Author:Gentlesprite
# Software:PyCharm
# File:drain_inputs.py
import asyncio


class DrainInputs:
    def _drain_inputs(self) -> None:
        """唤醒队列里仍在等待响应的请求,避免drive结束(恢复登录)后action()挂起。"""
        while not self.inputs.empty():
            try:
                _, _, future = self.inputs.get_nowait()
            except asyncio.QueueEmpty:
                break
            if future is not None and not future.done():
                future.set_result(None)
