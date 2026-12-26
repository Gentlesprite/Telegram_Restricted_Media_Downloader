# coding=UTF-8
# Author:Gentlesprite
# Software:PyCharm
# File:set_pause.py
from typing import Union
from asyncio import AbstractEventLoop

from trmd.language import _


class SetPause:
    def set_pause(self, paused: bool) -> dict:
        """按网页面板的请求切换全局暂停状态。

        切换标志与暂停事件必须在下载器的事件循环线程内完成,
        网页面板运行在独立的HTTP服务线程中,因此通过call_soon_threadsafe把动作投递到事件循环执行。

        Args:
            paused: True为暂停,False为恢复。

        Returns:
            dict: status为是否切换成功,失败时e_code为失败原因。
        """
        if self.downloader is None:
            return {'status': False, 'e_code': _('Config not loaded, cannot pause.')}
        if self.downloader is None:
            return {'status': False, 'e_code': _('Web panel not linked to TRMD.')}
        loop: Union[AbstractEventLoop, None] = self.downloader.loop
        if loop is None or not loop.is_running():
            return {'status': False, 'e_code': _('TRMD not running, cannot pause.')}

        def apply(_paused: bool) -> None:
            # 同一闭包内顺序切换标志与事件,避免HTTP线程读到不一致的中间状态。
            self.downloader.is_paused = _paused
            if _paused:
                self.downloader.pause_event.clear()
            else:
                self.downloader.pause_event.set()

        loop.call_soon_threadsafe(apply, paused)  # 投递到事件循环线程执行,无需等待即可确认已入队。
        return {'status': True}
