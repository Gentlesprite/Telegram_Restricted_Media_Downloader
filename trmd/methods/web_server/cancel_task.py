# coding=UTF-8
# Author:Gentlesprite
# Software:PyCharm
# File:cancel_task.py
from typing import Union
from asyncio import AbstractEventLoop

from trmd.language import _


class CancelTask:
    def cancel_task(
            self,
            link: Union[str, int, None] = None,
            message_id: Union[int, str, None] = None,
            chat_id: Union[int, str, None] = None
    ) -> dict:
        """按网页面板请求取消下载任务。

        取消需要标记任务状态并登记传输取消键,必须在下载器的事件循环线程内完成,
        因此通过call_soon_threadsafe把请求投递到事件循环执行。

        Args:
            link: 链接,与message_id同时给出时取消该链接下指定消息,单独给出时取消整个链接。
            message_id: 消息ID,需与link同时给出。
            chat_id: 频道ID,单独给出时取消该频道下全部下载;三者均不给出时取消全部。

        Returns:
            dict: status为是否受理成功,失败时e_code为失败原因。
        """
        if self.downloader is None:
            return {'status': False, 'e_code': _('Web panel not linked to TRMD.')}
        loop: Union[AbstractEventLoop, None] = self.downloader.loop
        if loop is None or not loop.is_running():
            return {'status': False, 'e_code': _('TRMD not running, cannot cancel tasks.')}
        loop.call_soon_threadsafe(self.downloader.cancel_download_from_web, link, message_id, chat_id)
        return {'status': True}
