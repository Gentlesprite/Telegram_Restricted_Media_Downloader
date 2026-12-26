# coding=UTF-8
# Author:Gentlesprite
# Software:PyCharm
# File:response_telegram_state.py
import json

from typing import Union

from trmd.enums import (
    WebLoginKey,
    WebLoginPhase
)
from trmd.methods.web_server import WebMethods as Web


class ResponseTelegramState:
    def _response_telegram_state(self) -> None:
        """返回Telegram登录状态快照,登录卡片在获得面板会话前轮询此接口。"""
        web: Union[Web, None] = getattr(self.server, 'web', None)
        login: Union[Web, None] = web if web and web.state is not None else None
        state: dict = login.login_snapshot() if login else {WebLoginKey.PHASE: WebLoginPhase.CHECKING}
        if login is not None and state.get(WebLoginKey.PHASE) == WebLoginPhase.CONNECTED:
            if login.state.granted:
                self.remember_session = True
            else:
                # Telegram已授权但面板会话已退出:不下发Cookie,并告知前端改走账号密码登录,避免卡在checking。
                state = {
                    WebLoginKey.PHASE: WebLoginPhase.CHECKING,
                    WebLoginKey.PASSWORD_REQUIRED: True
                }
        self._response_body(
            body=json.dumps(state, ensure_ascii=False).encode('UTF-8'),
            content_type='application/json; charset=utf-8'
        )
