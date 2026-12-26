# coding=UTF-8
# Author:Gentlesprite
# Software:PyCharm
# Time:2025-09-06 23:00:00
# File:uploader.py
import os
import asyncio

import pyrogram

from trmd.types import UploadTask
from trmd.stdio import ProgressBar
from trmd.methods.upload import UploadMethods


class TRMDUploader(UploadMethods):
    def __init__(
            self,
            downloader
    ):
        self.downloader = downloader  # 下载器实例,网页记录经它统一落库。
        self.client: pyrogram.Client = downloader.client
        self.loop: asyncio.AbstractEventLoop = downloader.loop
        self.event: asyncio.Event = asyncio.Event()
        self.pb: ProgressBar = downloader.pb
        self.is_premium: bool = self.client.me.is_premium
        self.current_task_num: int = 0
        self.is_bot_running = downloader.is_bot_running
        self.pause_event = downloader.pause_event  # 复用下载器的全局暂停事件,保证下载与上传状态一致。
        self.upload_queue: asyncio.Queue = asyncio.Queue()
        self.valid_link_cache = {}
        UploadTask.NOTIFY = downloader.done_notice
        UploadTask.DIRECTORY_NAME = os.path.join(UploadTask.DIRECTORY_NAME, str(downloader.my_id))
        asyncio.create_task(self.send_media_worker())

    @property
    def max_upload_retries(self) -> int:
        return self.downloader.user_config.max_upload_retries
