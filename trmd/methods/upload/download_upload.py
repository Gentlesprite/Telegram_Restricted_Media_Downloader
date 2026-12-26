# coding=UTF-8
# Author:Gentlesprite
# Software:PyCharm
# File:download_upload.py
import os
import asyncio

from trmd.types import UploadTask
from trmd.enums import UploadStatus


class DownloadUpload:
    def download_upload(self, with_upload: dict, file_path: str):
        if isinstance(with_upload, dict):
            asyncio.create_task(
                self.create_upload_task(
                    link=with_upload.get('link'),
                    upload_task=UploadTask(
                        chat_id=None,
                        file_path=file_path,
                        file_id=self.client.rnd_id(),
                        file_size=os.path.getsize(file_path),
                        file_part=[],
                        status=UploadStatus.PENDING,
                        with_delete=with_upload.get('with_delete'),
                        media_group=with_upload.get('media_group'),
                        message_id=with_upload.get('message_id'),
                        send_as_media_group=with_upload.get('send_as_media_group', False),
                        caption=with_upload.get('caption'),
                        caption_entities=with_upload.get('caption_entities'),
                        owner=with_upload.get('owner')
                    )
                )
            )
