# coding=UTF-8
# Author:Gentlesprite
# Software:PyCharm
# File:path.py
import os
import re
import shutil
import unicodedata

from typing import List

from trmd import log
from trmd.language import _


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


def get_file_size(file_path: str, temp_ext: str = '.temp') -> int:
    """获取文件大小，支持临时扩展名。"""
    if os.path.exists(file_path):
        return os.path.getsize(file_path)
    elif os.path.exists(file_path + temp_ext):
        return os.path.getsize(file_path + temp_ext)
    else:
        return 0
