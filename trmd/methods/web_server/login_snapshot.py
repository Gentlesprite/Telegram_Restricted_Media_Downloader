# coding=UTF-8
# Author:Gentlesprite
# Software:PyCharm
# File:login_snapshot.py
import math
import time

from trmd.enums import WebLoginKey


class LoginSnapshot:
    def login_snapshot(self) -> dict:
        """生成供前端轮询的登录状态快照,可在HTTP线程中安全调用。"""
        state = self.state
        now = time.monotonic()
        result = {
            WebLoginKey.PHASE: state.phase,
            WebLoginKey.SERVER_TIME: time.time(),
            WebLoginKey.ERROR: state.error,
            WebLoginKey.ACCOUNT: state.account,
            WebLoginKey.ATTEMPT: state.attempt,
            WebLoginKey.STEP: state.step,
            WebLoginKey.MODE: state.mode,
            WebLoginKey.QR_SVG: state.qr_svg,
            WebLoginKey.TOKEN: state.token,
            WebLoginKey.EXPIRES: state.expires,
            WebLoginKey.CHANNEL: state.channel,
            WebLoginKey.LENGTH: state.length,
            WebLoginKey.RESEND_AT: None if not state.resend_at else time.time() + max(0, state.resend_at - now),
            WebLoginKey.PASSWORD_HINT: state.password_hint,
            WebLoginKey.RETRY_AFTER: max(0, math.ceil(state.flood_until - now)),
            WebLoginKey.PHONE_AFTER: max(0, math.ceil(state.next_phone - now))
        }
        state.touched = now
        return result
