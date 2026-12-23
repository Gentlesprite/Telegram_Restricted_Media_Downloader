# coding=UTF-8
# Author:Gentlesprite
# Software:PyCharm
# File:web_login.py
"""网页面板的Telegram登录状态机,所有MTProto调用均运行在主事件循环上。"""

import io
import re
import time
import math
import secrets
import asyncio

from typing import Union
from dataclasses import (
    dataclass,
    field
)

import pyrogram

from pyrogram.qrlogin import QRLogin

from trmd import log
from trmd.language import _
from trmd.enums import (
    WebLoginPhase,
    WebLoginMethod,
    WebLoginAction,
    WebLoginError,
    WebLoginKey
)


class LoginError(Exception):
    """登录接口返回给前端的业务错误。"""

    def __init__(self, code: str, status: int = 400):
        self.code = code
        self.status = status
        super().__init__(code)


QR_RESULT: str = 'qr_result'
QR_FAILED: str = 'qr_failed'
RETRY: str = 'retry'


def make_qr_svg(url: str) -> str:
    """把登录链接渲染成SVG字符串,前端直接内嵌显示。"""
    try:
        import qrcode
        import qrcode.image.svg

        image = qrcode.make(
            url,
            image_factory=qrcode.image.svg.SvgPathImage,
            box_size=10,
            border=2
        )
        stream = io.BytesIO()
        image.save(stream)
        return stream.getvalue().decode('UTF-8')
    except Exception as e:  # noqa: BLE001.
        raise LoginError(WebLoginError.QR_FAILED) from e


def error_code(exc: Exception) -> str:
    """把Kurigram异常映射为前端可识别的错误码。"""
    errors = pyrogram.errors
    if isinstance(exc, errors.FloodWait):
        return WebLoginError.FLOOD_WAIT
    if isinstance(exc, errors.PhoneNumberInvalid):
        return WebLoginError.PHONE_INVALID
    if isinstance(exc, errors.PhoneCodeInvalid):
        return WebLoginError.CODE_INVALID
    if isinstance(exc, errors.PhoneCodeExpired):
        return WebLoginError.CODE_EXPIRED
    if isinstance(exc, errors.AuthTokenExpired):
        return WebLoginError.QR_EXPIRED
    if isinstance(exc, errors.BadRequest):
        return WebLoginError.BAD_REQUEST
    if isinstance(exc, (asyncio.TimeoutError, TimeoutError)):
        return WebLoginError.LOGIN_TIMEOUT
    if isinstance(exc, (ConnectionError, OSError)):
        return WebLoginError.NETWORK_ERROR
    return WebLoginError.LOGIN_FAILED


@dataclass
class WebLoginState:
    """网页登录的全部可变状态,收敛在单一数据类中。"""
    phase: str = WebLoginPhase.CHECKING
    error: Union[str, None] = None
    account: Union[dict, None] = None
    user: Union[pyrogram.types.User, None] = None
    attempt: str = ''
    step: int = 0
    mode: str = WebLoginMethod.QR
    qr_svg: str = ''
    token: str = ''
    expires: float = 0.0
    server_time: float = 0.0
    phone: str = ''
    phone_code_hash: str = ''
    channel: str = ''
    length: Union[int, None] = None
    resend_at: Union[float, None] = None
    password_hint: str = ''
    flood_until: float = 0.0
    next_phone: float = 0.0
    touched: float = field(default_factory=time.monotonic)
    granted: bool = False
    authorized: bool = False
    done: asyncio.Event = field(default_factory=asyncio.Event)


class WebLogin:
    """承载网页端二维码与手机号登录,登录后放行主流程继续启动。"""

    def __init__(self, downloader):
        self.downloader = downloader
        self.client = downloader.app.client
        self.loop = downloader.loop
        self.state = WebLoginState()
        self.inputs: asyncio.Queue = asyncio.Queue()
        self.task: Union[asyncio.Task, None] = None

    def start(self) -> None:
        """启动登录状态机驱动协程。"""
        if self.task is None or self.task.done():
            self.task = self.loop.create_task(self.drive())

    def close(self) -> None:
        """停止登录状态机驱动协程。"""
        task = self.task
        self.task = None
        if task is not None and not task.done():
            task.cancel()

    async def wait_ready(self) -> pyrogram.types.User:
        """等待网页授权完成并返回已登录用户。"""
        await self.state.done.wait()
        return self.state.user

    def snapshot(self) -> dict:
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
            WebLoginKey.RESEND_AT: state.resend_at,
            WebLoginKey.PASSWORD_HINT: state.password_hint,
            WebLoginKey.RETRY_AFTER: max(0, math.ceil(state.flood_until - now)),
            WebLoginKey.PHONE_AFTER: max(0, math.ceil(state.next_phone - now))
        }
        state.touched = now
        return result

    def dispatch(self, payload: dict) -> dict:
        """把HTTP请求投递到主事件循环,避免HTTP线程持有Telegram连接。"""
        future = asyncio.run_coroutine_threadsafe(self.action(payload), self.loop)
        return future.result(timeout=20)

    async def action(self, payload: dict) -> dict:
        """校验前端动作并投递到状态机,处理完成后返回最新快照。"""
        if not isinstance(payload, dict):
            raise LoginError(WebLoginError.BAD_REQUEST)
        state = self.state
        op = str(payload.get('action') or '')
        if op == WebLoginAction.RETRY and state.phase == WebLoginPhase.UNAVAILABLE:
            event = (RETRY, None)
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
            event = (WebLoginAction.START, (method, phone))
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
        return self.snapshot()

    async def drive(self) -> None:
        """在事件循环上驱动网页登录状态机。"""
        state = self.state
        await self.connect()
        try:
            me = await self.client.get_me()
        except pyrogram.errors.Unauthorized:
            await self.terminate()
            state.phase = WebLoginPhase.REQUIRED
            state.error = None
        except Exception as e:  # noqa: BLE001.
            await self.terminate()
            state.phase = WebLoginPhase.UNAVAILABLE
            state.error = error_code(e)
            log.warning(_('Telegram connection check failed due to "{error}".').format(error=e))
        else:
            if isinstance(me, pyrogram.types.User):
                await self.finish(me)
                return
            await self.terminate()
            state.phase = WebLoginPhase.SETUP
            return

        qr_login = None
        qr_task = None
        while True:
            action, value, future = await self.inputs.get()
            state.touched = time.monotonic()
            try:
                if action == RETRY:
                    state.phase = WebLoginPhase.REQUIRED
                    state.error = None
                elif action == WebLoginAction.START:
                    method, phone = value
                    await self.connect()
                    state.attempt = secrets.token_urlsafe(24)
                    state.mode = method
                    state.error = None
                    if method == WebLoginMethod.QR:
                        qr_login = QRLogin(self.client, [])
                        qr_task = self.loop.create_task(self.wait_qr(qr_login))
                        state.phase = WebLoginPhase.STARTING
                    else:
                        sent_code = await self.client.send_code(phone)
                        state.phone = phone
                        state.phone_code_hash = sent_code.phone_code_hash
                        state.channel = str(getattr(sent_code.type, 'name', '') or 'app').lower()
                        state.length = getattr(sent_code, 'length', None)
                        state.resend_at = None
                        state.phase = WebLoginPhase.CODE
                elif action == QR_FAILED:
                    qr_task = None
                    state.error = error_code(value)
                    state.phase = WebLoginPhase.UNAVAILABLE
                    state.attempt = ''
                    await self.terminate()
                elif action == WebLoginAction.CANCEL:
                    if qr_task is not None:
                        qr_task.cancel()
                        await asyncio.gather(qr_task, return_exceptions=True)
                    qr_task = None
                    qr_login = None
                    state.attempt = ''
                    state.qr_svg = ''
                    state.token = ''
                    state.error = None
                    state.phase = WebLoginPhase.REQUIRED
                    await self.terminate()
                elif action == WebLoginAction.RESEND:
                    if state.resend_at and time.time() < state.resend_at:
                        raise LoginError(WebLoginError.RESEND_UNAVAILABLE, 409)
                    sent_code = await self.client.send_code(state.phone)
                    state.phone_code_hash = sent_code.phone_code_hash
                    state.channel = str(getattr(sent_code.type, 'name', '') or 'app').lower()
                    state.length = getattr(sent_code, 'length', None)
                    state.resend_at = None
                    state.error = None
                elif action in (QR_RESULT, WebLoginAction.CODE, WebLoginAction.PASSWORD):
                    if action == QR_RESULT:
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
            except pyrogram.errors.SessionPasswordNeeded:
                state.phase = WebLoginPhase.PASSWORD
                state.error = None
                state.step += 1
                try:
                    state.password_hint = await self.client.get_password_hint()
                except Exception:  # noqa: BLE001.
                    state.password_hint = ''
            except LoginError as e:
                state.error = e.code
                if e.code == WebLoginError.FLOOD_WAIT:
                    now = time.monotonic()
                    state.flood_until = max(state.flood_until, now + 60)
            except Exception as e:  # noqa: BLE001.
                code = error_code(e)
                state.error = code
                if code == WebLoginError.FLOOD_WAIT:
                    state.flood_until = max(
                        state.flood_until,
                        time.monotonic() + max(1, getattr(e, 'value', 60))
                    )
                log.warning(_('Telegram login step failed due to "{error}".').format(error=e))
            finally:
                if future is not None and not future.done():
                    future.set_result(None)

    async def wait_qr(self, qr_login: QRLogin) -> None:
        """生成二维码并循环等待扫码,过期或超时自动刷新。"""
        state = self.state
        while True:
            try:
                await qr_login.recreate()
                state.token = getattr(qr_login, 'url', '')
                state.qr_svg = make_qr_svg(state.token) if state.token else ''
                expires = getattr(qr_login.r, 'expires', None)
                state.expires = float(expires) if expires else time.time() + 35
                state.server_time = time.time()
                state.error = None
                state.phase = WebLoginPhase.QR
                state.step += 1
                signed_in = await qr_login.wait(timeout=35 if expires is None else None)
            except asyncio.CancelledError:
                return
            except (asyncio.TimeoutError, pyrogram.errors.AuthTokenExpired):
                continue
            except Exception as e:  # noqa: BLE001.
                await self.inputs.put((QR_FAILED, e, None))
                return
            if signed_in is not None:
                await self.inputs.put((QR_RESULT, signed_in, None))
                return

    async def connect(self) -> None:
        """按实际连接状态建立连接,兼容重复connect异常。"""
        if self.client.is_connected:
            return
        try:
            await self.client.connect()
        except Exception as e:  # noqa: BLE001.
            if 'already connected' not in str(e).lower():
                raise

    async def terminate(self) -> None:
        """保存会话并断开连接,把客户端还原到start()可接管的干净状态。"""
        if not self.client.is_connected:
            return
        try:
            await self.client.storage.save()  # 落盘会话,确保重启后授权仍有效。
        except Exception:  # noqa: BLE001.
            log.debug(_('Failed to save the session during web login.'))
        try:
            await self.client.disconnect()  # 停止session的收发与心跳worker。
        except Exception:  # noqa: BLE001.
            log.debug(_('Failed to disconnect the client during web login.'))

    async def finish(self, user: pyrogram.types.User) -> None:
        """保存会话并放行主启动流程,初始化交由Client.start()统一完成。"""
        state = self.state
        await self.terminate()
        state.user = user
        state.account = {
            'id': str(user.id),
            'name': user.full_name or str(user.id)
        }
        state.phase = WebLoginPhase.CONNECTED
        state.error = None
        state.attempt = ''
        state.qr_svg = ''
        state.token = ''
        state.granted = True
        state.authorized = True
        state.done.set()
        log.info(_('Telegram login succeeded as "{name}".').format(name=state.account['name']))
