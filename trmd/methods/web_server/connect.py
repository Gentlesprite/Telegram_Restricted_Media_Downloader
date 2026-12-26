# coding=UTF-8
# Author:Gentlesprite
# Software:PyCharm
# File:connect.py
class Connect:
    async def connect(self) -> None:
        """按实际连接状态建立连接,兼容重复connect异常。"""
        if self.client.is_connected:
            return
        try:
            await self.client.connect()
        except Exception as e:  # noqa: BLE001.
            if 'already connected' not in str(e).lower():
                raise
