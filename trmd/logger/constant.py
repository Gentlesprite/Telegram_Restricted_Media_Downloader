# coding=UTF-8
# Author:Gentlesprite
# Software:PyCharm
# File:constant.py
import os

from trmd import APPDATA_PATH, SOFTWARE_SHORT_NAME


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
LOG_PATH = os.path.join(APPDATA_PATH, f'{SOFTWARE_SHORT_NAME}_LOG.log')
MAX_LOG_SIZE = 200 * 1024 * 1024  # 200MB
BACKUP_COUNT = 0  # 不保留日志文件。
LOG_FORMAT = '%(name_part)s%(caller_name)s%(file_func)s:%(lineno)d - %(message)s'
