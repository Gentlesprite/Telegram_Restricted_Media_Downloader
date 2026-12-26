# coding=UTF-8
# Author:Gentlesprite
# Software:PyCharm
# File:response_telegram_login.py
import json

from typing import Union

from trmd import log
from trmd.language import _
from trmd.enums import (
    WebLoginKey,
    WebLoginError,
    WebLoginPhase
)
from trmd.methods.web_server.login_error import LoginError
from trmd.methods.web_server import WebMethods as Web


class ResponseTelegramLogin:
    def _response_telegram_login(self) -> None:
        """处理Telegram登录动作,授权成功后下发网页面板会话Cookie。"""
        web: Union[Web, None] = getattr(self.server, 'web', None)
        try:
            if web is None or web.state is None:
                raise LoginError(WebLoginError.NOT_READY, 503)
            state: dict = web.dispatch(self._read_json())
        except LoginError as e:
            log.warning(_('Telegram login request failed due to "{error}"').format(error=e.code))
            self._response_body(
                body=json.dumps({'status': False, 'error': e.code}, ensure_ascii=False).encode('UTF-8'),
                content_type='application/json; charset=utf-8',
                status=e.status
            )
            return
        except Exception as e:  # noqa: BLE001.
            log.debug(_('Telegram login request failed due to "{error}"').format(error=e))
            self._response_body(
                body=json.dumps({'status': False, 'error': WebLoginError.LOGIN_FAILED}, ensure_ascii=False).encode(
                    'UTF-8'),
                content_type='application/json; charset=utf-8',
                status=500
            )
            return
        if state.get(WebLoginKey.PHASE) == WebLoginPhase.CONNECTED:
            self.remember_session = True
        self._response_body(
            body=json.dumps({'status': True, 'state': state}, ensure_ascii=False).encode('UTF-8'),
            content_type='application/json; charset=utf-8'
        )
