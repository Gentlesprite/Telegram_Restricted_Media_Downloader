# coding=UTF-8
# Author:Gentlesprite
# Software:PyCharm
# File:response_login.py
import json

from typing import Union

from trmd.methods.web_server import WebMethods as Web


class ResponseLogin:
    def _response_login(self) -> None:
        """校验登录卡片提交的账号密码。
        勾选"30天内免登录"才下发长期Cookie;未勾选时不下发Cookie,
        改为把令牌返回给前端存放在sessionStorage,关闭标签页即需重新登录。"""
        web: Union[Web, None] = getattr(self.server, 'web', None)
        payload: dict = self._read_json()
        if web is not None and web.state is not None and not web.state.authorized:
            self._response_body(
                body=json.dumps({'status': False, 'error': 'telegram_unauthorized'}, ensure_ascii=False).encode(
                    'UTF-8'),
                content_type='application/json; charset=utf-8',
                status=401
            )  # 未授权Telegram时禁止账号密码入口下发面板令牌。
            return
        ok: bool = False
        if web is not None:
            if not web.username:  # 未设置账号密码时直接放行。
                ok = True
            else:
                username: str = str(payload.get('username') or '')
                password: str = str(payload.get('password') or '')
                ok = username == web.username and password == web.password
        if ok:
            # 未勾选时不置 remember_session,即不下发任何Cookie;配置向导与面板首次登录逻辑一致。
            self.remember_session = bool(payload.get('remember')) or bool(web and web.config_guide is not None)
            self.first_login = bool(web and web.username)
        self._response_body(
            body=json.dumps(
                {
                    'status': ok,
                    'first_login': bool(ok and web and web.username),
                    'token': web.token if (ok and web is not None) else ''
                },
                ensure_ascii=False
            ).encode('UTF-8'),
            content_type='application/json; charset=utf-8',
            status=200 if ok else 401
        )
