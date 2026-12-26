# coding=UTF-8
# Author:Gentlesprite
# Software:PyCharm
# File:config.py
import os
import shutil
import datetime

from trmd import log
from trmd.language import _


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
