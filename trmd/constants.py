# coding=UTF-8
# Author:Gentlesprite
# Software:PyCharm
# File:constants.py
import os
import platform

import yaml

from trmd.language import _


class CustomDumper(yaml.Dumper):

    def represent_none(self, data):
        """自定义将yaml文件中None表示为~。"""
        return self.represent_scalar('tag:yaml.org,2002:null', '~')


class TestLevel:
    INFO: str = 'info'
    DEBUG: str = 'debug'
    CONSOLE_INFO: str = 'console_info'
    CONSOLE_DEBUG: str = 'console_debug'
    FILE_INFO: str = 'file_info'
    FILE_DEBUG: str = 'file_debug'

    @classmethod
    def console_info_levels(cls):
        return cls.INFO, cls.CONSOLE_INFO

    @classmethod
    def console_debug_levels(cls):
        return cls.DEBUG, cls.CONSOLE_DEBUG

    @classmethod
    def file_info_levels(cls):
        return cls.INFO, cls.FILE_INFO

    @classmethod
    def file_debug_levels(cls):
        return cls.DEBUG, cls.FILE_DEBUG

    @classmethod
    def console_show_all_levels(cls):
        return cls.DEBUG, cls.CONSOLE_DEBUG, cls.CONSOLE_INFO

    @classmethod
    def file_show_all_levels(cls):
        return cls.DEBUG, cls.FILE_DEBUG, cls.FILE_INFO

    def __iter__(self):
        for key, value in vars(self.__class__).items():
            if not key.startswith('_') and not callable(value):  # 排除特殊方法和属性。
                yield value


LOG_TIME_FORMAT = '[%Y-%m-%d %H:%M:%S]'
DOWNLOAD_TIMEOUT = 120
FORWARD_LIMIT = 33  # 每分钟允许的最大转发次数。
AUTHOR = 'Gentlesprite'
__version__ = '2.2.5'
__license__ = 'GPL-3.0-or-later'
__update_date__ = '2026-12-26 14:19:09'
__copyright__ = _('Copyright (C) {year} {author} <https://github.com/{author}>').format(year=f'2024-{__update_date__[:4]}', author=AUTHOR)  # @formatter:off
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
LOG_PATH = os.path.join(APPDATA_PATH, f'{SOFTWARE_SHORT_NAME}_LOG.log')
MAX_LOG_SIZE = 200 * 1024 * 1024  # 200MB
BACKUP_COUNT = 0  # 不保留日志文件。
LOG_FORMAT = '%(name_part)s%(caller_name)s%(file_func)s:%(lineno)d - %(message)s'
REFERRAL_RECORD_PATH: str = os.path.join(APPDATA_PATH, f'.{SOFTWARE_SHORT_NAME}_REFERRAL')
TRMD_WEB_SESSION: str = os.path.join(APPDATA_PATH, f'.{SOFTWARE_SHORT_NAME}_WEB_SESSION')

CustomDumper.add_representer(type(None), CustomDumper.represent_none)  # noqa.
