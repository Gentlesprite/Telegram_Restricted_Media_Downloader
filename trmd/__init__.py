# coding=UTF-8
# Author:Gentlesprite
# Software:PyCharm
# File:__init__.py
import os
import platform

import yaml

from trmd.language import _

__version__ = '2.2.5'
__license__ = 'GPL-3.0-or-later'
__update_date__ = '2026-12-26 21:17:46'
__copyright__ = _('Copyright (C) {year} {author} <https://github.com/{author}>').format(year=f'2024-{__update_date__[:4]}', author='Gentlesprite')  # @formatter:off
AUTHOR = 'Gentlesprite'
REQUIRE_KURIGRAM_VERSION = (2, 2, 28)
SOFTWARE_FULL_NAME = 'Telegram Restricted Media Downloader'
SOFTWARE_SHORT_NAME = 'TRMD'

PACKAGE_DIRECTORY: str = os.path.dirname(os.path.abspath(__file__))
PROJECT_PATH: str = os.path.dirname(PACKAGE_DIRECTORY)
APPDATA_PATH = os.path.join(
    os.environ.get('APPDATA') or os.environ.get('XDG_CONFIG_HOME', os.path.expanduser('~/.config')),
    SOFTWARE_SHORT_NAME)
GLOBAL_CONFIG_NAME = '.CONFIG.yaml'
GLOBAL_CONFIG_PATH = os.path.join(APPDATA_PATH, GLOBAL_CONFIG_NAME)
PLATFORM = platform.system()
REFERRAL_RECORD_PATH: str = os.path.join(APPDATA_PATH, f'.{SOFTWARE_SHORT_NAME}_REFERRAL')
TRMD_WEB_SESSION: str = os.path.join(APPDATA_PATH, f'.{SOFTWARE_SHORT_NAME}_WEB_SESSION')
DOWNLOAD_TIMEOUT = 120
FORWARD_LIMIT = 33  # 每分钟允许的最大转发次数。

from trmd import build_info, logger  # noqa: E402
from trmd.logger import (  # noqa: E402
    CONSOLE_LOG_LEVEL,
    FILE_LOG_LEVEL,
    TEST_LEVEL,
    CallerFilter,
    PyrogramQuietFilter,
    console,
    console_handler,
    file_handler,
    get_test_level,
    global_config,
    log,
    via_log_level,
    TestLevel,
    LOG_TIME_FORMAT,
    LOG_FORMAT,
    LOG_PATH,
    MAX_LOG_SIZE,
    BACKUP_COUNT
)
from trmd.build_info import (  # noqa: E402
    BUILD_META,
    BUILD_TIME,
    COMMIT,
    VERSION_SEMVER,
    VERSION_WITH_COMMIT,
    get_build_time,
    get_commit_hash
)
from trmd.yaml_dumper import CustomDumper  # noqa: E402

__all__ = [
    'APPDATA_PATH',
    'AUTHOR',
    'BACKUP_COUNT',
    'BUILD_META',
    'BUILD_TIME',
    'COMMIT',
    'CONSOLE_LOG_LEVEL',
    'DOWNLOAD_TIMEOUT',
    'FILE_LOG_LEVEL',
    'FORWARD_LIMIT',
    'GLOBAL_CONFIG_NAME',
    'GLOBAL_CONFIG_PATH',
    'LOG_FORMAT',
    'LOG_PATH',
    'LOG_TIME_FORMAT',
    'MAX_LOG_SIZE',
    'PACKAGE_DIRECTORY',
    'PLATFORM',
    'PROJECT_PATH',
    'REFERRAL_RECORD_PATH',
    'REQUIRE_KURIGRAM_VERSION',
    'SOFTWARE_FULL_NAME',
    'SOFTWARE_SHORT_NAME',
    'TEST_LEVEL',
    'TRMD_WEB_SESSION',
    'VERSION_SEMVER',
    'VERSION_WITH_COMMIT',
    'CallerFilter',
    'CustomDumper',
    'PyrogramQuietFilter',
    'TestLevel',
    '__copyright__',
    '__license__',
    '__update_date__',
    '__version__',
    'build_info',
    'console',
    'console_handler',
    'get_build_time',
    'get_commit_hash',
    'get_test_level',
    'global_config',
    'log',
    'logger',
    'via_log_level',
    'yaml',
]
