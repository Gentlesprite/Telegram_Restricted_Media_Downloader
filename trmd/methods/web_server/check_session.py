# coding=UTF-8
# Author:Gentlesprite
# Software:PyCharm
# File:check_session.py
class CheckSession:
    def check_session(self, token: str) -> bool:
        """校验浏览器提交的令牌是否有效,用于免密登录。"""
        return bool(token) and token == self.token
