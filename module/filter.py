# coding=UTF-8
# Author:Gentlesprite
# Software:PyCharm
# Time:2025-09-25 01:22:00
# File:filter.py
import datetime

from typing import Optional

import pyrogram

from module.enums import (
    DownloadType,
    DownloadTypeFilter
)


class Filter:
    @staticmethod
    def date_range(
            message: pyrogram.types.Message,
            start_date: Optional[float],
            end_date: Optional[float]
    ) -> bool:
        if start_date and end_date:
            return start_date <= datetime.datetime.timestamp(message.date) <= end_date
        elif start_date:
            return start_date <= datetime.datetime.timestamp(message.date)
        elif end_date:
            return datetime.datetime.timestamp(message.date) <= end_date
        return True

    @staticmethod
    def dtype(
            message: pyrogram.types.Message,
            download_type: DownloadTypeFilter
    ) -> bool:
        table: list = []
        for dtype in DownloadType():
            if getattr(message, dtype) and getattr(download_type, dtype):
                table.append(True)
            table.append(False)
        if True in table:
            return True
        return False

    @staticmethod
    def keyword_filter(
            message: pyrogram.types.Message,
            keywords: Optional[list],
            match_file_name: Optional[bool] = False,
            case_sensitive: bool = False,
            match_caption: bool = True
    ) -> bool:
        if not keywords:
            return True
        if case_sensitive:
            compared_keywords = keywords
        else:
            compared_keywords = [keyword.lower() for keyword in keywords]
        if match_caption:
            text = getattr(message, 'caption') or ''
            compared_text = text if case_sensitive else text.lower()
            if any(keyword in compared_text for keyword in compared_keywords):
                return True
        if not match_file_name:
            return False
        # photo,voice,live_photo没有file_name属性,仅在有该属性的媒体类型中匹配文件名。
        no_file_name_dtypes = (DownloadType.PHOTO, DownloadType.VOICE, DownloadType.LIVE_PHOTO)
        for dtype in DownloadType():
            if dtype in no_file_name_dtypes:
                continue
            media = getattr(message, dtype, None)
            file_name = getattr(media, 'file_name', None) if media else None
            if not file_name:
                continue
            compared_file_name = file_name if case_sensitive else file_name.lower()
            if any(keyword in compared_file_name for keyword in compared_keywords):
                return True
        return False
