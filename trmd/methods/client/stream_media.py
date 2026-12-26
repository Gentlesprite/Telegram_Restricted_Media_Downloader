# coding=UTF-8
# Author:Gentlesprite
# Software:PyCharm
# File:stream_media.py
import math

from contextlib import aclosing
from typing import Union, AsyncIterator

import pyrogram
from pyrogram import types
from pyrogram.file_id import FileId

from trmd.language import _
from trmd.enums import DownloadType


class StreamMedia:
    async def stream_media(
            self: "pyrogram.Client",
            message: Union["types.Message", str],
            limit: int = 0,
            offset: int = 0,
            download_type: str = None
    ) -> AsyncIterator[bytes]:

        if isinstance(message, types.Message) and message.live_photo is not None:
            # 实况照片消息同时含静态照片与动态视频,按实际下载类型选择下载内容。
            if download_type == DownloadType.LIVE_PHOTO:
                # 按实况照片下载时取视频部分,输出可播放的动态照片。
                file_id_obj = FileId.decode(message.live_photo.file_id)
                file_size: int = message.live_photo.file_size
            else:
                # 按普通照片下载时仅取静态照片部分。
                file_id_obj = FileId.decode(message.photo.file_id)
                file_size: int = message.photo.file_size
            if offset < 0:  # 负偏移表示从文件末尾倒数。
                if file_size == 0:
                    raise ValueError(_(
                        "Negative offset for live photo requires file_size"
                    ))

                chunks = math.ceil(file_size / 1024 / 1024)
                offset += chunks

            async with aclosing(self.get_file(file_id_obj, file_size, limit, offset)) as chunks:
                async for chunk in chunks:
                    yield chunk
            return

        available_media = (
            "audio", "document", "photo", "sticker",
            "animation", "video", "voice", "video_note", "new_chat_photo",
        )

        if isinstance(message, types.Message):
            for kind in available_media:
                media = getattr(message, kind, None)
                if media is not None:
                    break
            else:
                raise ValueError(_("This message doesn't contain any downloadable media"))
        else:
            media = message

        if isinstance(media, str):
            file_id_str = media
        else:
            file_id_str = media.file_id

        file_id_obj = FileId.decode(file_id_str)
        file_size = getattr(media, "file_size", 0)

        if offset < 0:
            if file_size == 0:
                raise ValueError(_(
                    "Negative offsets are not supported for file ids, pass a Message object instead"
                ))

            chunks = math.ceil(file_size / 1024 / 1024)
            offset += chunks

        async with aclosing(self.get_file(file_id_obj, file_size, limit, offset)) as chunks:
            async for chunk in chunks:
                yield chunk
