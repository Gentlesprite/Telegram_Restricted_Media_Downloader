# coding=UTF-8
# Author:Gentlesprite
# Software:PyCharm
# File:terminate.py
from trmd import log
from trmd.language import _


class Terminate:
    async def terminate(self) -> None:
        """保存会话并断开连接,把客户端还原到start()可接管的干净状态。"""
        if not self.client.is_connected:
            return
        try:
            await self.client.storage.save()  # 落盘会话,确保重启后授权仍有效。
        except Exception:  # noqa: noqa.
            log.debug(_('Failed to save the session during web login.'))
        try:
            await self.client.disconnect()  # 停止session的收发与心跳worker。
        except Exception:  # noqa: noqa.
            log.debug(_('Failed to disconnect the client during web login.'))
