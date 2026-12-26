# coding=UTF-8
# Author:Gentlesprite
# Software:PyCharm
# File:remove_listener.py
import asyncio

from typing import Union
from asyncio import AbstractEventLoop

from trmd import log
from trmd.language import _


class RemoveListener:
    def remove_listener(self, kind: str, link: str) -> dict:
        """按网页面板的请求移除已注册的监听下载或监听转发。

        移除动作需要在下载器的事件循环中执行,才能安全地让用户端向机器人发送命令,
        而网页面板运行在独立的HTTP服务线程中,因此把协程投递到事件循环并等待结果。

        Args:
            kind: 监听类型,download为监听下载,forward为监听转发。
            link: 监听下载为频道链接;监听转发为"监听频道 转发频道"。

        Returns:
            dict: status为是否移除成功,失败时e_code为失败原因。
        """
        if self.downloader is None:
            return {'status': False, 'e_code': _('Web panel not linked to TRMD.')}
        loop: Union[AbstractEventLoop, None] = self.downloader.loop
        if loop is None or not loop.is_running():
            return {'status': False, 'e_code': _('TRMD not running, cannot remove listener.')}
        future = asyncio.run_coroutine_threadsafe(
            self.downloader.cancel_listen_from_web(kind=kind, link=link),
            loop
        )
        try:
            return future.result(timeout=self.REMOVE_LISTEN_TIMEOUT)
        except Exception as e:
            log.debug(_('Failed to remove listener due to "{error}"').format(error=e))
            return {'status': False, 'e_code': _('Remove listener timed out, please retry later.')}
