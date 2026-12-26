# coding=UTF-8
# Author:Gentlesprite
# Software:PyCharm
# File:environment.py
import os
import re
import sys
import logging
import subprocess

from typing import Optional

import pyrogram

from trmd import (
    log,
    __update_date__,
    PLATFORM,
    FILE_LOG_LEVEL,
    CONSOLE_LOG_LEVEL,
    VERSION_SEMVER,
    SOFTWARE_SHORT_NAME,
    PROJECT_PATH,
    REQUIRE_KURIGRAM_VERSION
)
from trmd.language import _
from trmd.parser import PARSE_ARGS


def is_nuitka() -> bool:
    """检查是否处于Nuitka编译环境。"""
    return '__compiled__' in globals()


def is_pyinstaller() -> bool:
    """检查是否处于Pyinstaller编译环境。"""
    return bool(getattr(sys, 'frozen', False))


def is_frozen() -> bool:
    """检查是否处于打包(冻结)环境,兼容Nuitka与Pyinstaller。"""
    return is_pyinstaller() or is_nuitka()


def is_docker() -> bool:
    """检查是否在Docker容器中运行。"""
    # 检查/.dockerenv文件是否存在。 # noqa.
    if os.path.exists('/.dockerenv'):  # noqa.
        log.debug(_('Detected "/.dockerenv", currently running in a "Docker" container.'))  # noqa.
        return True

    # 检查/proc/1/cgroup中是否包含"docker"。
    try:
        with open('/proc/1/cgroup', 'r') as f:
            content: str = f.read()
            if 'docker' in content or 'kubepods' in content:  # noqa.
                log.debug(
                    _('Detected "/proc/1/cgroup" container identifier, currently running in a "Docker" container.'))
                return True
    except (FileNotFoundError, IOError):
        pass
    except Exception:  # noqa.
        pass

    log.debug(_('No container identifier detected, currently running in a non-"Docker" environment.'))
    return False


def is_production_environment() -> bool:
    """判断是否处于未打包的源码(非冻结)且非Docker环境,兼容Nuitka与PyInstaller。"""
    return not (is_frozen() or is_docker())


def get_branch() -> str:
    """获取当前git分支,仅dev分支返回dev,其余情况返回main。"""
    if not is_production_environment():
        return 'main'
    if not os.path.isdir(os.path.join(PROJECT_PATH, '.git')):
        return 'main'
    try:
        completed = subprocess.run(
            ['git', 'branch', '--show-current'],
            cwd=PROJECT_PATH,
            capture_output=True,
            text=True
        )
        if completed.returncode == 0 and completed.stdout.strip() == 'dev':
            return 'dev'
    except Exception:  # noqa.
        pass
    return 'main'


def get_nuitka_version():
    compiled = globals().get('__compiled__')
    if compiled is None:
        return None
    return f'{compiled.major}.{compiled.minor}.{compiled.micro}'


def get_executable_path() -> str:
    """获取真实可执行文件路径,打包环境(Nuitka单文件)返回原始exe真实路径,源码环境返回入口脚本路径。"""
    exe_path: str = sys.argv[0]  # Nuitka单文件下sys.argv[0]为原始exe真实路径。
    if not os.path.dirname(exe_path):  # 经PATH启动时仅为命令名(无目录),回退sys.executable。
        exe_path = sys.executable
    return os.path.abspath(exe_path)


def get_work_directory() -> str:
    """获取工作目录,打包环境取原始可执行文件所在目录,源码环境取当前工作目录。"""
    if is_frozen():  # 单文件打包(Nuitka/Pyinstaller)会把文件解压到临时目录运行,sys.executable/__file__均可能指向临时目录。
        if is_nuitka():  # Nuitka单文件:sys.executable指向临时解压目录,只有sys.argv[0]才是原始exe真实路径。
            exe_path: str = sys.argv[0]
        else:
            exe_path: str = sys.executable  # noqa, PyInstaller单文件:sys.executable即原始exe真实路径(sys._MEIPASS才是临时目录)。
            if not os.path.dirname(exe_path):  # 经PATH启动导致sys.executable仅为命令名(无目录)时,回退到sys.argv[0]。
                exe_path = sys.argv[0]
        work_directory: str = os.path.dirname(os.path.abspath(exe_path))
    else:
        work_directory = os.getcwd()  # 源码与控制台脚本均使用当前工作目录存放配置与缓存。
    return work_directory


def check_kurigram_version(warning: Optional[bool] = False) -> bool:
    if is_nuitka():
        return True
    show_current_pyrogram_version: str = pyrogram.__version__
    current_pyrogram_version: tuple = tuple(map(int, show_current_pyrogram_version.split('.')))
    require_pyrogram_version: tuple = REQUIRE_KURIGRAM_VERSION
    show_require_pyrogram_version = '.'.join(map(str, require_pyrogram_version))
    if current_pyrogram_version < require_pyrogram_version:
        if warning:
            log.warning(
                _('Current kurigram version {current} is lower than the required version {required}. If compatibility issues occur, use {executable} -m pip install kurigram=={required} to upgrade to {required}.').format(
                    current=show_current_pyrogram_version,
                    required=show_require_pyrogram_version,
                    executable=sys.executable
                ))
        return False
    elif current_pyrogram_version != require_pyrogram_version:
        if warning:
            log.warning(
                _('Current kurigram version {current} is higher than the required version {required}. If compatibility issues occur, use {executable} -m pip install kurigram=={required} to downgrade to {required}.').format(
                    current=show_current_pyrogram_version,
                    required=show_require_pyrogram_version,
                    executable=sys.executable
                ))
        return False
    else:
        log.info(
            _('Current kurigram version {current} matches the required version {required}.').format(
                current=show_current_pyrogram_version,
                required=show_require_pyrogram_version
            ))

    return True


def check_environment():
    log.info(_('{app_name}:{version}, update date: {update_date}.').format(
        app_name=SOFTWARE_SHORT_NAME,
        version=VERSION_SEMVER,
        update_date=__update_date__
    ))
    log.info(
        _('File log level: "{file_level}", console log level: "{console_level}".').format(
            file_level=logging.getLevelName(FILE_LOG_LEVEL),
            console_level=logging.getLevelName(CONSOLE_LOG_LEVEL)
        ))
    log.info(_('Work directory: "{work_directory}".').format(work_directory=get_work_directory()))
    if is_nuitka():
        log.info(
            _('Detected "__compiled__", currently running in a "Nuitka" compiled build, version: {version}.').format(
                version=get_nuitka_version()
            ))
    elif is_pyinstaller():
        log.info(_('Detected "sys.frozen", currently running in a "PyInstaller" packaged build.'))
    elif is_docker():
        log.info(_('Detected "Docker" container identifier, currently running in a "Docker" container.'))
    else:
        log.info(_('Currently running in the "source code" environment.'))
        check_kurigram_version(warning=True)


def check_update(
        remote_version: str,
        local_version: str
) -> str:
    """按"主版本.次版本.修订号"逐段比较版本号,远程版本更高时返回该版本号,否则返回空字符串。"""
    if not isinstance(remote_version, str) or not isinstance(local_version, str):
        return ''
    # 只取数字段参与比较,忽略前后缀,保证"v2.0.1"与"2.0.1"等价。
    remote: list = [int(i) for i in re.findall(pattern=r'\d+', string=remote_version)]
    local: list = [int(i) for i in re.findall(pattern=r'\d+', string=local_version)]
    # 位数不足时补0,保证"2.0"与"2.0.0"等价。
    size: int = max(len(remote), len(local))
    remote += [0] * (size - len(remote))
    local += [0] * (size - len(local))
    if remote <= local:
        return ''
    return remote_version


def ctrl_c():
    if PLATFORM == 'Windows':
        if getattr(PARSE_ARGS, 'test', False) and is_production_environment():
            return None
        subprocess.run('pause', shell=True)
