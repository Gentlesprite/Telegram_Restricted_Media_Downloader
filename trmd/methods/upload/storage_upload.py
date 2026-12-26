# coding=UTF-8
# Author:Gentlesprite
# Software:PyCharm
# File:storage_upload.py
import os

from trmd.types import UploadTask
from trmd.path_tool import split_path
from trmd.utils import ChatInfo
from trmd.storage import (
    StorageType,
    TRMDStorage
)


class StorageUpload:
    def storage_upload(
            self,
            upload_task: UploadTask,
            status: str,
            error_msg: str = ''
    ) -> None:
        """登记上传记录,经下载器统一落库,失败只记日志不影响主流程。"""

        file_name: str = upload_task.file_name or split_path(upload_task.file_path).get('file_name') or ''
        self.downloader.add_web_storage(
            TRMDStorage(
                storage_type=StorageType.UPLOAD,
                chat_id=upload_task.chat_id,
                chat_name=ChatInfo.get(upload_task.chat_id),
                message_id=upload_task.message_id,
                file_name=file_name,
                file_path=upload_task.file_path,
                file_size=upload_task.file_size,
                file_type=os.path.splitext(file_name)[1].lstrip('.'),
                status=status,
                error_msg=error_msg,
                link=''
            )
        )
