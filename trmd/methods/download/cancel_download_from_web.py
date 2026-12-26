# coding=UTF-8
# Author:Gentlesprite
# Software:PyCharm
# File:cancel_download_from_web.py
from typing import Union

from trmd.types import DownloadTask


class CancelDownloadFromWeb:
    @staticmethod
    def cancel_download_from_web(
            link: Union[str, int, None] = None,
            message_id: Union[int, str, None] = None,
            chat_id: Union[int, str, None] = None
    ) -> int:
        """由网页面板触发取消下载,只做状态标记,传输循环会在下一分块或暂停轮询时响应。"""
        return DownloadTask.request_cancel(link=link, message_id=message_id, chat_id=chat_id)
