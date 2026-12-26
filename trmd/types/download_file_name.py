# coding=UTF-8
# Author:Gentlesprite
# Software:PyCharm
# File:download_file_name.py
import os
import datetime

from typing import Union

import pyrogram

from trmd import log
from trmd.language import _
from trmd.enums import DownloadType
from trmd.path_tool import (
    get_extension,
    is_split_archive,
    extract_full_extension
)


class DownloadFileName:
    def __init__(
            self,
            message: pyrogram.types.Message,
            download_type: Union[str, 'DownloadType']
    ):
        self.message = message
        self.download_type = download_type

    def get_video_filename(self):
        """处理视频文件的文件名。"""
        default_mtype: str = 'video/mp4'  # v1.2.8 健全获取文件名逻辑。
        media_object = getattr(self.message, self.download_type)
        title: Union[str, None] = getattr(media_object, 'file_name', None)  # v1.2.8 修复当文件名不存在时,下载报错问题。
        try:
            if isinstance(title, str):
                if title.lower().startswith('video_'):  # v1.5.6 尝试修复以日期命名的标题重复下载的问题。
                    title = None
            if title is None:
                title: str = 'None'
            else:
                title: str = os.path.splitext(title)[0]
        except Exception as e:
            title: str = 'None'
            log.warning(_('Failed to get file name, renamed to "{title}" due to "{error}"').format(
                title=title,
                error=e
            ))
        return '{} - {}.{}'.format(
            getattr(self.message, 'id', '0'),
            title,
            get_extension(
                file_id=media_object.file_id,
                mime_type=getattr(media_object, 'mime_type', default_mtype),
                dot=False
            )
        )

    def get_photo_filename(self):
        """处理图片文件的文件名。"""
        default_mtype: str = 'image/jpg'  # v1.2.8 健全获取文件名逻辑。
        media_object = getattr(self.message, self.download_type)
        extension: str = 'unknown'
        if self.download_type == DownloadType.LIVE_PHOTO:
            media_object = getattr(self.message, DownloadType.LIVE_PHOTO)
            extension = 'mov'
        elif self.download_type == DownloadType.PHOTO:
            extension: str = get_extension(
                file_id=media_object.file_id,
                mime_type=default_mtype,
                dot=False
            )
        elif self.download_type == DownloadType.DOCUMENT:
            extension: str = get_extension(
                file_id=media_object.file_id,
                mime_type=getattr(media_object, 'mime_type', default_mtype),
                dot=False
            )
        return '{} - {}.{}'.format(
            getattr(self.message, 'id', '0'),
            getattr(media_object, 'file_unique_id', 'None'),
            extension
        )

    def get_document_filename(self):
        """处理文档文件的文件名。"""
        try:
            document_obj = getattr(self.message, self.download_type)
            _mime_type = getattr(document_obj, 'mime_type')
            if 'video' in _mime_type:
                return self.get_video_filename()
            elif 'image' in _mime_type:
                return self.get_photo_filename()
            elif _mime_type:
                origin_filename = getattr(document_obj, 'file_name', None)
                if origin_filename and is_split_archive(origin_filename):
                    log.warning(
                        _('Split archive "{filename}" detected; the original filename was kept to preserve volume references. Handle name conflicts manually.').format(
                            filename=origin_filename
                        ))
                    return origin_filename
                return self.get_filename()

        except (AttributeError, Exception) as e:
            log.info(_('Failed to find the extension of the document file due to "{error}"').format(
                error=e
            ))
            file_id = getattr(self.message, 'id', '0')
            time_format = '%Y-%m-%d_%H-%M-%S'
            return f'{file_id} - {datetime.datetime.now().strftime(time_format)}.unknown'

    def get_filename(self):
        try:
            origin_extension = None
            media_obj = getattr(self.message, self.download_type)
            _mime_type = getattr(media_obj, 'mime_type')
            _origin_file_name = getattr(media_obj, 'file_name', None)

            if _origin_file_name:
                origin_extension = extract_full_extension(_origin_file_name)

            if not origin_extension:
                origin_extension = get_extension(
                    file_id=media_obj.file_id,
                    mime_type=_mime_type,
                    dot=False
                )

            return '{} - {}.{}'.format(
                getattr(self.message, 'id', '0'),
                getattr(media_obj, 'file_unique_id', 'None'),
                origin_extension
            )
        except Exception as e:
            log.info(_('Failed to find the extension of the {download_type} file due to "{error}"').format(
                download_type=self.download_type,
                error=e
            ))
            file_id = getattr(self.message, 'id', '0')
            time_format = '%Y-%m-%d_%H-%M-%S'
            return f'{file_id} - {datetime.datetime.now().strftime(time_format)}.unknown'
