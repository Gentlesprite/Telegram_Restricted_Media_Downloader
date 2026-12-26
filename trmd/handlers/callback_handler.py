# coding=UTF-8
# Author:Gentlesprite
# Software:PyCharm
# File:callback_handler.py
from abc import (
    ABC,
    abstractmethod
)

from trmd.handlers.callback_context import CallbackContext


class CallbackHandler(ABC):
    """回调处理器基类,子类声明exact/prefixes匹配集合并实handle。"""
    exact: tuple = ()
    prefixes: tuple = ()

    def match(self, data: str) -> bool:
        return data in self.exact or data.startswith(self.prefixes)

    @abstractmethod
    async def handle(self, ctx: CallbackContext) -> None:
        ...
