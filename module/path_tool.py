# coding=UTF-8
# Author:Gentlesprite
# Software:PyCharm
# Time:2023-11-13 20:34:13
# File:path_tool.py
import os
import re
import shutil
import struct
import hashlib
import datetime
import mimetypes
import unicodedata

from io import BytesIO
from typing import (
    List,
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

from module import log
from module.language import _
from module.enums import Extension

MIMETYPES = mimetypes.MimeTypes()


def split_path(path: str) -> dict:
    """将传入路径拆分为目录名和文件名并以字典形式返回。"""
    directory, file_name = os.path.split(path)
    return {
        'directory': directory,
        'file_name': file_name
    }


def __is_exist(file_path: str) -> bool:
    """判断文件路径是否存在。"""
    return not os.path.isdir(file_path) and os.path.exists(file_path)


def compare_file_size(a_size: int, b_size: int) -> bool:
    """比较文件的大小是否一致。"""
    return a_size == b_size


def is_file_duplicate(save_directory: str, sever_file_size: int) -> bool:
    """判断文件是否重复。"""
    return __is_exist(save_directory) and compare_file_size(os.path.getsize(save_directory), sever_file_size)


def validate_title(title: str) -> str:
    """验证并修改(如果不合法)标题的合法性。"""
    r_str = r"[/\\:*?\"<>|\n]"  # '/ \ : * ? " < > |'
    new_title = re.sub(r_str, "_", title)
    return new_title


def truncate_filename(path: str, limit: int = 230) -> str:
    # https://github.com/tangyoha/telegram_media_downloader/blob/a3a9c2bed89ea8fd4db0b6616f055dfa11208362/utils/format.py#L195
    """将文件名截断到最大长度。
    Parameters
    ----------
    path: str
        文件名路径

    limit: int
        文件名长度限制（以UTF-8 字节为单位）

    Returns
    -------
    str
        如果文件名的长度超过限制，则返回截断后的文件名;否则返回原始文件名。
    """
    p, f = os.path.split(os.path.normpath(path))
    f, e = os.path.splitext(f)
    f_max = limit - len(e.encode('utf-8'))
    f = unicodedata.normalize('NFC', f)
    f_trunc = f.encode()[:f_max].decode('utf-8', errors='ignore')
    return os.path.join(p, f_trunc + e)


def gen_backup_config(old_path: str, absolute_backup_dir: str, error_config: bool = False) -> str:
    """备份配置文件。"""

    try:
        os.makedirs(absolute_backup_dir, exist_ok=True)
    except PermissionError as e:
        log.error(_('Insufficient permission to create directory "{directory}" due to "{error}"').format(
            directory=absolute_backup_dir,
            error=e
        ))
        raise SystemExit(1)
    except OSError as e:
        log.error(_('Failed to create directory "{directory}" due to "{error}"').format(
            directory=absolute_backup_dir,
            error=e
        ))
        raise SystemExit(1)

    time_format: str = '%Y-%m-%d_%H-%M-%S'
    error_flag: str = 'error_' if error_config else ''
    new_path: str = os.path.join(
        absolute_backup_dir,
        f'{error_flag}history_{datetime.datetime.now().strftime(time_format)}_config.yaml'
    )

    try:
        shutil.move(old_path, new_path)
        return new_path
    except FileNotFoundError as e:
        log.error(_('Source file "{old_path}" does not exist due to "{error}"').format(
            old_path=old_path,
            error=e
        ))
        raise SystemExit(1)
    except PermissionError as e:
        log.error(_('Insufficient permission to move "{old_path}" -> "{new_path}" due to "{error}"').format(
            old_path=old_path,
            new_path=new_path,
            error=e
        ))
        raise SystemExit(1)
    except Exception as e:
        log.error(_('Failed to move "{old_path}" -> "{new_path}" due to "{error}"').format(
            old_path=old_path,
            new_path=new_path,
            error=e
        ))
        raise SystemExit(1)


def safe_delete(file_p_d: str) -> bool:
    """删除文件或目录。"""
    try:
        if os.path.isdir(file_p_d):
            shutil.rmtree(file_p_d)
            return True
        elif os.path.isfile(file_p_d):
            os.remove(file_p_d)
            return True
        else:
            log.warning(_('"{path}" is not a valid file or directory, cannot delete.').format(path=file_p_d))
            return False
    except FileNotFoundError:
        return True
    except PermissionError as e:
        log.error(_('Insufficient permission to delete "{path}" due to "{error}"').format(
            path=file_p_d,
            error=e
        ))
        return False
    except Exception as e:
        log.error(_('Failed to delete "{path}" due to "{error}"').format(
            path=file_p_d,
            error=e
        ), exc_info=True)
        return False


def safe_scan_directory_file(
        directory: str
) -> List[str]:
    """扫描目录下的文件并返回文件名的列表。"""
    with os.scandir(directory) as entries:
        return [entry.name for entry in entries if entry.is_file()]


def safe_replace(origin_file: str, overwrite_file: str) -> dict:
    e_code = None
    if not os.path.isfile(origin_file):
        e_code = _('"{origin_file}" does not exist or is not a file.').format(origin_file=origin_file)
        return {'e_code': e_code}

    try:
        os.replace(origin_file, overwrite_file)
    except OSError as e:
        if 'Invalid cross-device link' in str(e):
            try:
                shutil.move(origin_file, overwrite_file)
            except Exception as e2:
                e_code = _('Failed to move the file due to "{error}"').format(error=e2)
        else:
            e_code = _('Failed to overwrite the file due to "{error}"').format(error=e)

    return {'e_code': e_code}


def move_to_save_directory(temp_file_path: str, save_directory: str) -> dict:
    """移动文件到指定路径。"""
    try:
        os.makedirs(save_directory, exist_ok=True)
        if os.path.isdir(save_directory):
            file_name: str = split_path(temp_file_path).get('file_name')
            if os.path.exists(os.path.join(save_directory, file_name)):
                return {'e_code': _(
                    '"{file_name}" already exists in the save path and cannot be moved, please resolve the conflict manually.').format(
                    file_name=file_name
                )}
            shutil.move(temp_file_path, save_directory)
            log.info(_('Moving file to save directory: "{temp_path}" -> "{save_directory}".').format(
                temp_path=temp_file_path,
                save_directory=save_directory
            ))
            return {'e_code': None}
        else:
            save_directory: str = os.path.join(os.getcwd(), 'downloads')
            os.makedirs(save_directory, exist_ok=True)
            shutil.move(temp_file_path, save_directory)
            log.info(_('Moving file to save directory: "{temp_path}" -> "{save_directory}".').format(
                temp_path=temp_file_path,
                save_directory=save_directory
            ))
            return {'e_code': _(
                '"{save_directory}" is not a directory, the file was downloaded to the default directory.').format(
                save_directory=save_directory
            )}
    except FileExistsError as e:
        return {'e_code': _('"{save_directory}" already exists, cannot save again due to "{error}"').format(
            save_directory=save_directory,
            error=e
        )}
    except PermissionError as e:
        return {
            'e_code': _(
                'The process has no access to "{save_directory}", it may be read-only, locked by another process, or the current user has no write permission due to "{error}"').format(
                save_directory=save_directory,
                error=e
            )}
    except Exception as e:
        return {'e_code': _('Unexpected error due to "{error}"').format(error=e)}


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


def get_file_size(file_path: str, temp_ext: str = '.temp') -> int:
    """获取文件大小，支持临时扩展名。"""
    if os.path.exists(file_path):
        return os.path.getsize(file_path)
    elif os.path.exists(file_path + temp_ext):
        return os.path.getsize(file_path + temp_ext)
    else:
        return 0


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


def calc_sha256(file_path, chunk_size=8192) -> Union[str, None]:
    sha256_hash = hashlib.sha256()

    try:
        with open(file_path, 'rb') as f:
            while True:
                chunk = f.read(chunk_size)
                if not chunk:
                    break
                sha256_hash.update(chunk)
        return sha256_hash.hexdigest()
    except PermissionError as e:
        log.error(_('Insufficient permission to calculate file SHA256 due to "{error}"').format(
            error=e
        ))
    except Exception as e:
        log.exception(_('Failed to calculate file SHA256 due to "{error}"').format(error=e))
