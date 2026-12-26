# coding=UTF-8
# Author:Gentlesprite
# Software:PyCharm
# File:drive.py
import asyncio
import time

import pyrogram
from pyrogram.qrlogin import QRLogin
from pyrogram.errors import SessionPasswordNeeded
from sqlite3 import OperationalError

from trmd import log
from trmd.language import _
from trmd.enums import (
    WebLoginError,
    WebLoginEvent,
    WebLoginPhase,
    WebLoginAction,
    WebLoginMethod
)
from trmd.methods.web_server.login_error import LoginError


class Drive:
    async def drive(self) -> None:
        """在事件循环上驱动网页登录状态机。"""
        state = self.state
        if await self._check_existing_session():
            self._drain_inputs()
            return

        qr_task = None
        while True:
            try:
                action, value, future = await asyncio.wait_for(
                    self.inputs.get(), timeout=self.UNAVAILABLE_RETRY_INTERVAL
                )
            except asyncio.TimeoutError:
                # 空闲且停在unavailable时自动重连校验本地session,实现来网自愈;
                # 与手动RETRY同处drive串行循环,不会并发判断或堆积事件。
                if state.phase == WebLoginPhase.UNAVAILABLE and await self._check_existing_session():
                    self._drain_inputs()
                    return
                continue
            state.touched = time.monotonic()
            try:
                if action == WebLoginEvent.RETRY:
                    # 重新连接:先用本地session重连校验,已授权则直接恢复登录,避免有session却被踢去重新登录。
                    if await self._check_existing_session():
                        self._drain_inputs()
                        return
                elif action == WebLoginAction.START:
                    method, phone = value
                    try:
                        await asyncio.wait_for(self.connect(), timeout=self.LOGIN_START_TIMEOUT)
                        if method == WebLoginMethod.QR:
                            qr_task = self.loop.create_task(self.wait_qr(QRLogin(self.client, [])))
                        else:
                            sent_code = await asyncio.wait_for(
                                self.client.send_code(phone), timeout=self.LOGIN_START_TIMEOUT
                            )
                            state.phone = phone
                            state.phone_code_hash = sent_code.phone_code_hash
                            state.channel = str(getattr(sent_code.type, 'name', '') or 'app').lower()
                            state.length = getattr(sent_code, 'length', None)
                            state.resend_at = time.monotonic() + (getattr(sent_code, 'timeout', None) or 60)
                            state.phase = WebLoginPhase.CODE
                    except BaseException:
                        # 启动失败(connect/send_code异常或取消)清理attempt并回退phase,
                        # 否则残留attempt会让后续START一直被判LOGIN_BUSY。
                        state.attempt = ''
                        state.phase = WebLoginPhase.REQUIRED
                        raise
                elif action == WebLoginEvent.QR_FAILED:
                    qr_task = None
                    if isinstance(value, SessionPasswordNeeded):
                        state.error = None
                        state.phase = WebLoginPhase.PASSWORD
                        state.step += 1
                        try:
                            state.password_hint = await self.client.get_password_hint()
                        except Exception:  # noqa: noqa.
                            state.password_hint = ''
                    else:
                        state.error = self.error_code(value)
                        state.phase = WebLoginPhase.UNAVAILABLE
                        state.attempt = ''
                        log.warning(_('QR login failed due to "{error}"').format(error=value))
                        await self.terminate()
                elif action == WebLoginAction.CANCEL:
                    if qr_task is not None:
                        qr_task.cancel()
                        try:
                            await asyncio.wait_for(
                                asyncio.gather(qr_task, return_exceptions=True),
                                timeout=self.QR_STOP_TIMEOUT
                            )
                        except asyncio.TimeoutError:
                            log.debug(_('QR task stop timed out.'))
                    qr_task = None
                    state.attempt = ''
                    state.qr_svg = ''
                    state.token = ''
                    state.error = None
                    state.phase = WebLoginPhase.REQUIRED
                    await self.terminate()
                elif action == WebLoginAction.RESEND:
                    if state.resend_at and time.monotonic() < state.resend_at:
                        raise LoginError(WebLoginError.RESEND_UNAVAILABLE, 409)
                    # 断开重连走干净会话再发码,与START一致,避免旧连接上重复send_code不投递验证码。
                    await self.terminate()
                    await asyncio.wait_for(self.connect(), timeout=self.LOGIN_START_TIMEOUT)
                    sent_code = await asyncio.wait_for(
                        self.client.send_code(state.phone), timeout=self.LOGIN_START_TIMEOUT
                    )
                    state.phone_code_hash = sent_code.phone_code_hash
                    state.channel = str(getattr(sent_code.type, 'name', '') or 'app').lower()
                    state.length = getattr(sent_code, 'length', None)
                    state.resend_at = time.monotonic() + (getattr(sent_code, 'timeout', None) or 60)
                    state.error = None
                elif action in (WebLoginEvent.QR_RESULT, WebLoginAction.CODE, WebLoginAction.PASSWORD):
                    if action == WebLoginEvent.QR_RESULT:
                        qr_task = None
                        signed_in = value
                    elif action == WebLoginAction.CODE:
                        signed_in = await self.client.sign_in(
                            state.phone,
                            state.phone_code_hash,
                            value
                        )
                    else:
                        signed_in = await self.client.check_password(value)
                    if isinstance(signed_in, pyrogram.types.TermsOfService):
                        await self.client.accept_terms_of_service(signed_in.id)
                        signed_in = await self.client.get_me()
                    if not isinstance(signed_in, pyrogram.types.User):
                        raise LoginError(WebLoginError.SIGNUP_UNSUPPORTED)
                    await self.finish(signed_in)
                state.step += 1
            except SessionPasswordNeeded:
                state.phase = WebLoginPhase.PASSWORD
                state.error = None
                state.step += 1
                try:
                    state.password_hint = await self.client.get_password_hint()
                except Exception:  # noqa: noqa.
                    state.password_hint = ''
            except LoginError as e:
                state.error = e.code
                log.debug(_('Web login step failed due to "{error}"').format(error=e.code))
                if e.code == WebLoginError.FLOOD_WAIT:
                    now = time.monotonic()
                    state.flood_until = max(state.flood_until, now + 60)
            except OperationalError as e:
                state.fatal = e  # 交由wait_ready向外抛给主流程,命中MULTI_SESSION_TIP。
                state.done.set()
                return
            except Exception as e:  # noqa: noqa.
                code = self.error_code(e)
                state.error = code
                if code == WebLoginError.FLOOD_WAIT:
                    state.flood_until = max(
                        state.flood_until,
                        time.monotonic() + max(1, getattr(e, 'value', 60))
                    )
                log.warning(_('Telegram login step failed due to "{error}"').format(error=e))
            finally:
                if future is not None and not future.done():
                    future.set_result(None)
