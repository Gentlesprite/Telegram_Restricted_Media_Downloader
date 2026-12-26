# coding=UTF-8
# Author:Gentlesprite
# Software:PyCharm
# File:wait_qr.py
import asyncio
import time

from pyrogram.qrlogin import QRLogin
from pyrogram.errors import AuthTokenExpired

from trmd import log
from trmd.language import _
from trmd.enums import (
    WebLoginEvent,
    WebLoginPhase
)


class WaitQr:
    async def wait_qr(self, qr_login: QRLogin) -> None:
        """生成二维码并循环等待扫码,过期或超时自动刷新(照搬终端authorize_qr的QR逻辑)。"""
        state = self.state
        timeout = self.QR_WAIT_TIMEOUT

        async def recreate() -> bool:
            try:
                await asyncio.wait_for(qr_login.recreate(), timeout=timeout)
                return True
            except (asyncio.TimeoutError, AuthTokenExpired) as _e:
                await self.inputs.put((WebLoginEvent.QR_FAILED, _e, None))
                return False

        if not await recreate():
            return
        while True:
            try:
                state.token = getattr(qr_login, 'url', '')
                state.qr_svg = self.make_qr_svg(state.token) if state.token else ''
                expires = getattr(qr_login.r, 'expires', None)
                state.expires = float(expires) if expires else time.time() + 35
                state.server_time = time.time()
                state.error = None
                state.phase = WebLoginPhase.QR
                state.step += 1
                if expires is None:  # LoginTokenMigrateTo无expires,使用固定超时避免库报错。
                    signed_in = await asyncio.wait_for(qr_login.wait(timeout=35), timeout=timeout)
                else:
                    signed_in = await asyncio.wait_for(qr_login.wait(), timeout=timeout)
                if signed_in:
                    await self.inputs.put((WebLoginEvent.QR_RESULT, signed_in, None))
                    return
            except asyncio.CancelledError:
                return
            except asyncio.TimeoutError:
                log.debug(_('Recreating QR code due to timeout'))
                if not await recreate():
                    return
            except AuthTokenExpired:
                log.debug(_('Recreating QR code due to auth token expiration'))
                if not await recreate():
                    return
            except Exception as e:  # noqa: BLE001.
                await self.inputs.put((WebLoginEvent.QR_FAILED, e, None))
                return
