# coding=UTF-8
# Author:Gentlesprite
# Software:PyCharm
# File:log_message.py
class LogMessage:
    def log_message(self, fmt, *args) -> None:
        """屏蔽默认的请求日志,避免污染终端输出。"""
