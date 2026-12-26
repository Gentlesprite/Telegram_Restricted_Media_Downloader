# coding=UTF-8
# Author:Gentlesprite
# Software:PyCharm
# File:login_error.py
class LoginError(Exception):
    """登录接口返回给前端的业务错误。"""

    def __init__(self, code: str, status: int = 400):
        self.code = code
        self.status = status
        super().__init__(code)
