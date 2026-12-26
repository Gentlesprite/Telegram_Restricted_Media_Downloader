# coding=UTF-8
# Author:Gentlesprite
# Software:PyCharm
# File:close_login.py
class CloseLogin:
    def close_login(self) -> None:
        """停止登录状态机驱动协程。"""
        task = self.login_task
        self.login_task = None
        if task is not None and not task.done():
            task.cancel()
