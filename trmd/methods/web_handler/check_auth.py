# coding=UTF-8
# Author:Gentlesprite
# Software:PyCharm
# File:check_auth.py
import base64

from typing import Union

from trmd.methods.web_server import WebMethods as Web


class CheckAuth:
    def _check_auth(self) -> bool:
        """校验认证:必须先完成Telegram授权,再校验Cookie、临时令牌或Basic认证。"""
        self.remember_session = False
        self.first_login = False
        web: Union[Web, None] = getattr(self.server, 'web', None)
        if web is not None and web.state is not None and not web.state.authorized:
            self._response_unauthorized()  # Telegram未授权时拒绝一切面板数据接口与一键登录链接。
            return False
        if web is None or not web.username:
            return True
        if web.check_session(self._get_cookie()):
            return True  # 浏览器已被记住,无需重复输入密码。
        authorization: str = self.headers.get('Authorization', '')
        if authorization.startswith('Bearer '):
            # 未勾选"30天内免登录"时不发Cookie,前端把令牌存sessionStorage并随请求带来,关闭标签页即失效。
            if web.check_session(authorization.split(' ', 1)[1].strip()):
                return True
        if not authorization.startswith('Basic '):
            self._response_unauthorized()
            return False
        try:
            credential: str = base64.b64decode(authorization.split(' ', 1)[1]).decode('UTF-8')
        except Exception:  # noqa.
            self._response_unauthorized()
            return False
        if credential != f'{web.username}:{web.password}':
            self._response_unauthorized()
            return False
        self.remember_session = True  # 首次认证成功,响应时下发Cookie。
        self.first_login = True  # 走到这里说明请求未携带有效Cookie,即本次为首次登录。
        return True
