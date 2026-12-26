# coding=UTF-8
# Author:Gentlesprite
# Software:PyCharm
# File:web.py
import asyncio
import time

from dataclasses import (
    dataclass,
    field
)
from typing import Union

import pyrogram

from trmd.language import _


class WebMeta:
    IP: str = 'IP'
    PORT: str = 'port'
    USERNAME: str = 'username'
    PASSWORD: str = 'password'
    COOKIE_NAME: str = 'TRMD_WEB_SESSION'
    DEFAULT_PORT: int = 2921
    BIND_IP: str = '0.0.0.0'
    PROTOCOL: str = 'http'
    CONFIG_FILE: str = 'config.html'
    INDEX_FILE: str = 'index.html'
    BODY_TAG_PATTERN: bytes = rb'<body\b[^>]*>'
    REMEMBER_COOKIE_MAX_AGE: int = 30 * 24 * 3600


class WebLoginPhase:
    """网页登录的阶段。"""
    CHECKING: str = 'checking'
    REQUIRED: str = 'required'
    STARTING: str = 'starting'
    QR: str = 'qr'
    CODE: str = 'code'
    PASSWORD: str = 'password'
    CONNECTED: str = 'connected'
    UNAVAILABLE: str = 'unavailable'
    BUSY: str = 'busy'
    CANCELLING: str = 'cancelling'
    SETUP: str = 'setup'
    SAVING: str = 'saving'


class WebLoginMethod:
    """网页登录的方式。"""
    QR: str = 'qr'
    PHONE: str = 'phone'


class WebLoginAction:
    """网页登录的动作。"""
    START: str = 'start'
    CODE: str = 'code'
    RESEND: str = 'resend'
    PASSWORD: str = 'password'
    CANCEL: str = 'cancel'
    RETRY: str = 'retry'


class WebLoginEvent:
    """网页登录状态机内部事件。"""
    QR_RESULT: str = 'qr_result'
    QR_FAILED: str = 'qr_failed'
    RETRY: str = 'retry'


class WebLoginError:
    """网页登录返回给前端的错误码。"""
    PHONE_INVALID: str = 'phone_invalid'
    CODE_INVALID: str = 'code_invalid'
    CODE_EXPIRED: str = 'code_expired'
    PASSWORD_INVALID: str = 'password_invalid'
    BAD_REQUEST: str = 'bad_request'
    FLOOD_WAIT: str = 'flood_wait'
    LOGIN_TIMEOUT: str = 'login_timeout'
    NETWORK_ERROR: str = 'network_error'
    STALE_ATTEMPT: str = 'stale_attempt'
    LOGIN_BUSY: str = 'login_busy'
    NOT_READY: str = 'not_ready'
    SIGNUP_UNSUPPORTED: str = 'signup_unsupported'
    QR_EXPIRED: str = 'qr_expired'
    QR_FAILED: str = 'qr_failed'
    RESEND_UNAVAILABLE: str = 'resend_unavailable'
    LOGIN_FAILED: str = 'login_failed'
    TELEGRAM_UNAUTHORIZED: str = 'telegram_unauthorized'


class WebLoginKey:
    """网页登录状态快照的字段名。"""
    PHASE: str = 'phase'
    SERVER_TIME: str = 'serverTime'
    ERROR: str = 'error'
    ACCOUNT: str = 'account'
    ATTEMPT: str = 'attempt'
    STEP: str = 'step'
    MODE: str = 'mode'
    QR_SVG: str = 'qrSvg'
    TOKEN: str = 'token'
    EXPIRES: str = 'expires'
    CHANNEL: str = 'channel'
    LENGTH: str = 'length'
    RESEND_AT: str = 'resendAt'
    PASSWORD_HINT: str = 'passwordHint'
    RETRY_AFTER: str = 'retryAfter'
    PHONE_AFTER: str = 'phoneAfter'
    PASSWORD_REQUIRED: str = 'passwordRequired'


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
    fatal: Union[BaseException, None] = None  # 需向外抛给主流程的致命异常(如多开导致的OperationalError)。
    done: asyncio.Event = field(default_factory=asyncio.Event)


class Issues:
    PROXY_CONFIG_TIP = _(
        '🛡️ [#79FCD4]Proxy setup guide[/#79FCD4] [#FF79D4]Visit:[/#FF79D4]\n🌐 [link=https://gentlesprite.github.io/Telegram_Restricted_Media_Downloader/guide/Q%26A/#issue-14-error-0-keyerror-0-or-pyrogramconnectionconnectionconnect68-unable-to-connect-due-to-network-issuesconnection-timed-out-or-error-richrun1504-error-on-login-reason]https://gentlesprite.github.io/Telegram_Restricted_Media_Downloader/guide/Q%26A/#issue-14-error-0-keyerror-0-or-pyrogramconnectionconnectionconnect68-unable-to-connect-due-to-network-issuesconnection-timed-out-or-error-richrun1504-error-on-login-reason[/link]')
    DOCKER_HOST_IP_TIP = _(
        '🐳 In a Docker environment, the IP in the link is the container IP, not the host IP. Please access it using the host IP and port.')
    MULTI_SESSION_TIP = _(
        '🔧 [#FF79D4]Solution[/#FF79D4] [#FCFF79](choose one):[/#FCFF79]\n[#D4FC79]1. Close redundant instances.[/#D4FC79]\n[#D4FC79]2. Use[/#D4FC79] "[#79FCD4]{executable} --session SESSION[/#79FCD4]" [#D4FC79]to specify a new SESSION location and retry[/#D4FC79] ([#FFB579]replace SESSION with the actual path[/#FFB579]).')
    UPDATE_PACKAGE_TIP = _(
        '❌ [#FF7979]Detected that ({package_name}) version {current_version} does not match the required version {require_version}[/#FF7979][#FCFF79], which may cause compatibility issues and abnormal behavior.[/#FCFF79]\n⚖️ [#D4FC79]Please use[/#D4FC79] [#79FCD4]{command}[/#79FCD4] [#D4FC79]to upgrade or downgrade to the required version {require_version} and retry[/#D4FC79][#D4FC79].[/#D4FC79]')

    def __iter__(self):
        for key, value in vars(self.__class__).items():
            if not key.startswith('_') and not callable(value):  # 排除特殊方法和属性。
                yield value
