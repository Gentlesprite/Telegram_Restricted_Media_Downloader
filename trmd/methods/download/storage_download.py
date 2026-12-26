# coding=UTF-8
# Author:Gentlesprite
# Software:PyCharm
# File:storage_download.py
import os

import pyrogram

from trmd.storage import (
    StorageType,
    TRMDStorage
)
from trmd.utils import (
    ChatInfo,
    parse_chat_id,
    get_message_dtype
)


class StorageDownload:
    def storage_download(
            self,
            message: pyrogram.types.Message,
            link: str,
            file_name: str,
            file_size: int,
            status: str,
            error_msg: str = ''
    ) -> None:
        """登记下载记录,文件路径取下载完成后的最终保存路径。"""

        if self.storage_database is None:
            return
        chat = getattr(message, 'chat', None)
        chat_id = parse_chat_id(link, getattr(chat, 'id', None))
        self.add_web_storage(
            TRMDStorage(
                storage_type=StorageType.DOWNLOAD,
                chat_id=chat_id,
                chat_name=ChatInfo.get(chat_id) or str(
                    getattr(chat, 'title', '') or getattr(chat, 'first_name', '') or ''),
                message_id=getattr(message, 'id', None),
                file_name=file_name,
                file_path=os.path.join(self.env_save_directory(message), file_name),
                file_size=file_size,
                file_type=get_message_dtype(message, self.user_config.download_type) or '',
                status=status,
                error_msg=error_msg,
                link=str(link)
            )
        )
