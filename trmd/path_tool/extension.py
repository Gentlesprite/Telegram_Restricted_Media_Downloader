# coding=UTF-8
# Author:Gentlesprite
# Software:PyCharm
# File:extension.py
import os
import re
import mimetypes
import struct

from io import BytesIO
from typing import (
    Union,
    Optional
)

from pyrogram.file_id import (
    FileType,
    b64_decode,
    rle_decode,
    PHOTO_TYPES,
    WEB_LOCATION_FLAG,
    FILE_REFERENCE_FLAG
)

from trmd.language import _
from trmd.enums import Extension

MIMETYPES = mimetypes.MimeTypes()


def get_extension(file_id: str, mime_type: str, dot: bool = True) -> str:
    """获取文件的扩展名。
    更多扩展名见: https://www.iana.org/assignments/media-types/media-types.xhtml
    """

    if not file_id:
        if dot:
            return '.unknown'
        return 'unknown'

    file_type = __get_file_type(file_id)

    guessed_extension = __guess_extension(mime_type)

    if file_type in PHOTO_TYPES:
        extension = Extension.PHOTO.get(mime_type, 'jpg')
    elif file_type == FileType.VOICE:
        extension = guessed_extension or 'ogg'
    elif file_type in (FileType.VIDEO, FileType.ANIMATION, FileType.VIDEO_NOTE):
        extension = guessed_extension or Extension.VIDEO.get(mime_type, 'mp4')
    elif file_type == FileType.DOCUMENT:
        if 'video' in mime_type:
            extension = guessed_extension or Extension.VIDEO.get(mime_type, 'mp4')
        elif 'image' in mime_type:
            extension = guessed_extension or Extension.PHOTO.get(mime_type, 'jpg')  # v1.2.8 修复获取图片格式时,实际指向为视频字典的错误。
        else:
            extension = guessed_extension or 'zip'
    elif file_type == FileType.STICKER:
        extension = guessed_extension or 'webp'
    elif file_type == FileType.AUDIO:
        extension = guessed_extension or 'mp3'
    else:
        extension = 'unknown'

    if dot:
        extension = '.' + extension
    return extension


def __guess_extension(mime_type: str) -> Optional[str]:
    """如果扩展名不是None，则从没有点的MIME类型返回中猜测文件扩展名。"""
    extension = MIMETYPES.guess_extension(mime_type, strict=True)
    return extension[1:] if extension and extension.startswith('.') else extension


def __get_file_type(file_id: str) -> FileType:
    """获取文件类型。"""
    decoded = rle_decode(b64_decode(file_id))

    # File id versioning. Major versions lower than 4 don't have a minor version
    major = decoded[-1]

    if major < 4:
        buffer = BytesIO(decoded[:-1])
    else:
        buffer = BytesIO(decoded[:-2])

    file_type, __ = struct.unpack('<ii', buffer.read(8))

    file_type &= ~WEB_LOCATION_FLAG
    file_type &= ~FILE_REFERENCE_FLAG

    try:
        file_type = FileType(file_type)
    except ValueError as exc:
        raise ValueError(_('File ID: "{file_id}", unknown file type: "{file_type}".').format(
            file_id=file_id,
            file_type=file_type
        )) from exc
    return file_type


def get_mime_from_extension(file_path: str) -> str:
    ext = file_path.split('.')[-1].lower()
    return Extension.REVERSE.get(ext, 'application/octet-stream')


def extract_full_extension(filename: Union[str, None]):
    """
    提取完整的文件扩展名，支持多段扩展名。
    """
    if not filename or not isinstance(filename, str):
        return None

    filename = filename.strip()
    if not filename:
        return None

    multi_ext_patterns = [
        r'\.(7z|rar|zip|r\d+|z\d+|s\d+|t\d+)\.\d+$',  # 压缩文件分卷格式。
        r'\.(tar|zip|7z|rar)(\.(gz|bz2|xz|zip|7z|rar))+$',  # 多段压缩格式
        r'\.(tar\.(gz|bz2|xz)|[a-z0-9]+\.\d+)$'  # 常见的多段扩展名
    ]

    for pattern in multi_ext_patterns:
        match = re.search(pattern, filename, re.IGNORECASE)
        if match:
            full_ext = match.group(0).lstrip('.')
            return full_ext

    # 普通文件,返回最后一个扩展名。
    base_ext = os.path.splitext(filename)[-1]
    if base_ext:
        return base_ext.lstrip('.')

    return None


def is_split_archive(filename: Union[str, None]) -> bool:
    """判断是否为分卷压缩包。

    分卷必须保留原始文件名:加message_id前缀会让解压缩软件找不到续卷引用。
    只认三类明确带卷号的命名,普通压缩包(含.tar.gz等多段扩展名)一律返回False:
    1. 数字后缀卷号: xxx.zip.001 / xxx.7z.002 / xxx.rar.003 / xxx.tar.gz.004
    2. 旧式卷号扩展: xxx.r00 / xxx.z01 / xxx.s02 / xxx.t03
    3. part前缀卷号: xxx.part1.rar / xxx.part01.zip / xxx.part001.7z
    4. 裸数字卷号: xxx.001 / xxx.002(HJSplit等字节分割器产物,三位以上避免与.s01两位编号冲突)。
    """
    if not filename or not isinstance(filename, str):
        return False
    name = filename.strip()
    split_patterns = [
        r'\.(7z|rar|zip|tar(\.(gz|bz2|xz))?)\.\d+$',
        r'\.[rzst]\d{2,}$',
        r'\.part\d+\.(7z|rar|zip|tar(\.(gz|bz2|xz))?)$',
        r'\.\d{3,}$'
    ]
    for pattern in split_patterns:
        if re.search(pattern, name, re.IGNORECASE):
            return True
    return False
