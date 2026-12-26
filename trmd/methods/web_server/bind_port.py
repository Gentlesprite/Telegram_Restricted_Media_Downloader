# coding=UTF-8
# Author:Gentlesprite
# Software:PyCharm
# File:bind_port.py
import socket


class BindPort:
    @staticmethod
    def _bind_port(port: int) -> int:
        """绑定指定端口,返回实际占用的端口。"""
        # 不设置SO_REUSEADDR,否则Windows下会绑到已被占用的端口,导致连接被其它进程接管。
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            s.bind(('', port))
            return s.getsockname()[1]
