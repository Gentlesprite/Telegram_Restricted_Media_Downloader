# coding=UTF-8
# Author:Gentlesprite
# Software:PyCharm
# File:check_save_directory.py
import os

from trmd.language import _
from trmd.enums import SaveDirectoryPrefix


class CheckSaveDirectory:
    @staticmethod
    def _check_save_directory(path: str, allow_create: bool = True) -> dict:
        """非交互地校验保存目录。

        剥离通配符占位符后判断目录,不存在时按allow_create决定是否直接创建。

        Args:
            path: 新的保存目录,允许包含通配符占位符。
            allow_create: 目录不存在时是否直接创建;False时不创建,并在结果中标记need_confirm,
                由网页面板先向用户二次确认,避免静默创建拼错的目录。

        Returns:
            dict: status为校验是否通过;不通过时e_code为失败原因;
                need_confirm为True表示目录不存在且尚未创建。
        """
        if not path:
            return {'status': False, 'e_code': _('Save directory cannot be empty.')}
        clean_path: str = path
        for placeholder in SaveDirectoryPrefix():
            if placeholder in clean_path:
                clean_path = clean_path.replace(placeholder, '')
        clean_path = os.path.normpath(clean_path)
        drive, tail = os.path.splitdrive(clean_path)
        invalid: list = [c for c in '<>:"|?*' if c in tail]
        if invalid:
            return {'status': False, 'e_code': _('Path contains invalid characters: "{chars}".').format(
                chars='、'.join(sorted(set(invalid)))
            )}
        if os.path.isdir(clean_path):
            return {'status': True}
        if not allow_create:
            return {'status': False, 'need_confirm': True}  # 目录不存在,交由网页面板二次确认后再创建。
        try:
            os.makedirs(clean_path, exist_ok=True)
        except Exception as e:
            return {'status': False, 'e_code': _('Directory invalid or cannot be created due to "{error}"').format(
                error=e
            )}
        if not os.path.isdir(clean_path):
            return {'status': False, 'e_code': _('Save directory is not a valid directory.')}
        return {'status': True}
