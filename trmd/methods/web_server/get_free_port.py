# coding=UTF-8
# Author:Gentlesprite
# Software:PyCharm
# File:get_free_port.py
from trmd import log
from trmd.language import _
from trmd.methods.web_server.bind_port import BindPort


class GetFreePort:
    @staticmethod
    def get_free_port(port: int) -> int:
        """获取可用端口,指定端口被占用时自动分配。"""
        try:
            return BindPort._bind_port(port)
        except OSError as e:
            log.warning(
                _('Unable to use port {port}, a new port was automatically assigned due to "{error}"').format(
                    port=port,
                    error=e
                ))
            return BindPort._bind_port(0)
