# coding=UTF-8
# Author:Gentlesprite
# Software:PyCharm
# File:action.py
import re
import time
import secrets

from trmd.enums import (
    WebLoginError,
    WebLoginEvent,
    WebLoginPhase,
    WebLoginAction,
    WebLoginMethod
)
from trmd.methods.web_server.login_error import LoginError


class Action:
    async def action(self, payload: dict) -> dict:
        """校验前端动作并投递到状态机,处理完成后返回最新快照。"""
        if not isinstance(payload, dict):
            raise LoginError(WebLoginError.BAD_REQUEST)
        state = self.state
        op = str(payload.get('action') or '')
        if op == WebLoginAction.RETRY and state.phase == WebLoginPhase.UNAVAILABLE:
            event = (WebLoginEvent.RETRY, None)
        elif op == WebLoginAction.START:
            if state.phase not in (WebLoginPhase.REQUIRED, WebLoginPhase.UNAVAILABLE) or state.attempt:
                raise LoginError(WebLoginError.LOGIN_BUSY, 409)
            now = time.monotonic()
            if now < state.flood_until or now < state.next_phone:
                raise LoginError(WebLoginError.FLOOD_WAIT, 429)
            method = str(payload.get('method') or '')
            phone = str(payload.get('phone') or '')
            if method not in (WebLoginMethod.QR, WebLoginMethod.PHONE):
                raise LoginError(WebLoginError.PHONE_INVALID)
            if method == WebLoginMethod.PHONE:
                if not re.fullmatch(r'\+[1-9][0-9]{4,14}', phone):
                    raise LoginError(WebLoginError.PHONE_INVALID)
                state.next_phone = now + 30
            elif phone:
                raise LoginError(WebLoginError.BAD_REQUEST)
            # 立即进入starting过渡态并返回快照,由drive后台执行connect/send_code,
            # 前端先显示"正在发送验证码"中间态,避免乐观跳验证码页后再被错误弹回。
            state.attempt = secrets.token_urlsafe(24)
            state.mode = method
            state.error = None
            state.phase = WebLoginPhase.STARTING
            self.inputs.put_nowait((WebLoginAction.START, (method, phone), None))
            return self.login_snapshot()
        else:
            if (not state.attempt or payload.get('attempt') != state.attempt
                    or type(payload.get('step')) is not int or payload.get('step') != state.step):
                raise LoginError(WebLoginError.STALE_ATTEMPT, 409)
            value = payload.get('value')
            if op == WebLoginAction.CANCEL:
                event = (WebLoginAction.CANCEL, None)
            elif op == WebLoginAction.RESEND and state.phase == WebLoginPhase.CODE:
                event = (WebLoginAction.RESEND, None)
            elif op == WebLoginAction.CODE and state.phase == WebLoginPhase.CODE:
                if not isinstance(value, str) or not value.strip() or len(value.encode('UTF-8')) > 256:
                    raise LoginError(WebLoginError.BAD_REQUEST)
                event = (WebLoginAction.CODE, value.strip())
            elif op == WebLoginAction.PASSWORD and state.phase == WebLoginPhase.PASSWORD:
                if not isinstance(value, str) or not value or len(value.encode('UTF-8')) > 1024:
                    raise LoginError(WebLoginError.BAD_REQUEST)
                event = (WebLoginAction.PASSWORD, value)
            else:
                raise LoginError(WebLoginError.STALE_ATTEMPT, 409)
        future = self.loop.create_future()
        self.inputs.put_nowait((event[0], event[1], future))
        await future
        return self.login_snapshot()
