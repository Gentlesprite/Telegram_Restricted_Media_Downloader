# coding=UTF-8
# Author:Gentlesprite
# Software:PyCharm
# File:cancel_upload_task.py
from typing import Union
from asyncio import AbstractEventLoop

from trmd.language import _


class CancelUploadTask:
    def cancel_upload_task(
            self,
            chat_id: Union[str, int, None] = None,
            file_path: Union[str, None] = None
    ) -> dict:
        """按网页面板请求取消上传任务。

        与下载取消同理,通过call_soon_threadsafe投递到事件循环线程执行。

        Args:
            chat_id: 频道ID,单独给出时取消该频道下全部上传。
            file_path: 文件路径,给出时取消单个上传任务;两者均不给出时取消全部。

        Returns:
            dict: status为是否受理成功,失败时e_code为失败原因。
        """
        if self.downloader is None:
            return {'status': False, 'e_code': _('Web panel not linked to TRMD.')}
        loop: Union[AbstractEventLoop, None] = self.downloader.loop
        if loop is None or not loop.is_running():
            return {'status': False, 'e_code': _('TRMD not running, cannot cancel tasks.')}
        loop.call_soon_threadsafe(self.downloader.cancel_upload_from_web, chat_id, file_path)
        return {'status': True}
