# coding=UTF-8
# Author:Gentlesprite
# Software:PyCharm
# File:cancel_upload_from_web.py
from typing import Union

from trmd.types import UploadTask


class CancelUploadFromWeb:
    @staticmethod
    def cancel_upload_from_web(
            chat_id: Union[str, int, None] = None,
            file_path: Union[str, None] = None
    ) -> int:
        """由网页面板触发取消上传,标记状态并cancel分片协程,worker会跳过已取消的任务。"""
        return UploadTask.request_cancel(chat_id=chat_id, file_path=file_path)
