# coding=UTF-8
# Author:Gentlesprite
# Software:PyCharm
# File:start_login.py
class StartLogin:
    def start_login(self) -> None:
        """启动登录状态机驱动协程。"""
        if self.login_task is None or self.login_task.done():
            self.login_task = self.loop.create_task(self.drive())
