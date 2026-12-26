# coding=UTF-8
# Author:Gentlesprite
# Software:PyCharm
# File:error_code.py
import asyncio

from pyrogram.errors import (
    FloodWait,
    BadRequest,
    PhoneCodeExpired,
    PhoneCodeInvalid,
    PhoneNumberInvalid,
    AuthTokenExpired
)

from trmd.enums import WebLoginError


class ErrorCode:
    @staticmethod
    def error_code(exc: Exception) -> str:
        """把Kurigram异常映射为前端可识别的错误码。"""
        if isinstance(exc, FloodWait):
            return WebLoginError.FLOOD_WAIT
        if isinstance(exc, PhoneNumberInvalid):
            return WebLoginError.PHONE_INVALID
        if isinstance(exc, PhoneCodeInvalid):
            return WebLoginError.CODE_INVALID
        if isinstance(exc, PhoneCodeExpired):
            return WebLoginError.CODE_EXPIRED
        if isinstance(exc, AuthTokenExpired):
            return WebLoginError.QR_EXPIRED
        if isinstance(exc, BadRequest):
            return WebLoginError.BAD_REQUEST
        if isinstance(exc, (asyncio.TimeoutError, TimeoutError)):
            return WebLoginError.LOGIN_TIMEOUT
        if isinstance(exc, (ConnectionError, OSError)):
            return WebLoginError.NETWORK_ERROR
        return WebLoginError.LOGIN_FAILED
