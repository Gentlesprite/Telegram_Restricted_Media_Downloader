# coding=UTF-8
# Author:Gentlesprite
# Software:PyCharm
# File:__init__.py
import os
import sys
import logging

from logging.handlers import RotatingFileHandler

import yaml

from rich.console import Console
from rich.logging import RichHandler

from trmd import APPDATA_PATH, GLOBAL_CONFIG_PATH
from trmd.logger.constant import (
    TestLevel,
    LOG_TIME_FORMAT,
    LOG_FORMAT,
    LOG_PATH,
    MAX_LOG_SIZE,
    BACKUP_COUNT
)
from trmd.logger.filter import CallerFilter, PyrogramQuietFilter


def via_log_level(log_level: str, param_name: str, default_level: int = logging.INFO) -> bool:
    if log_level not in ['CRITICAL', 'FATAL', 'ERROR', 'WARN', 'WARNING', 'INFO', 'DEBUG', 'NOTSET']:
        with open(file=GLOBAL_CONFIG_PATH, mode='w', encoding='UTF-8') as file:
            global_config[param_name] = logging.getLevelName(default_level)
            yaml.dump(global_config, file)
        return False
    return True


def get_test_level() -> str:
    """从命令行参数解析--test的等级。"""
    for arg in sys.argv[1:]:
        if arg == '--test':
            return TestLevel.INFO
        if arg.startswith('--test='):
            value = arg.split('=', 1)[1].strip().lower()
            if value in TestLevel():
                return value
            return TestLevel.INFO
    return ''


console = Console(log_path=False, log_time_format=LOG_TIME_FORMAT)
FILE_LOG_LEVEL: int = logging.INFO
CONSOLE_LOG_LEVEL: int = logging.WARNING
TEST_LEVEL: str = get_test_level()
os.makedirs(APPDATA_PATH, exist_ok=True)  # v1.2.6修复初次运行打开报错问题。
# 配置日志文件处理器(文件记录)
file_handler = RotatingFileHandler(
    filename=LOG_PATH,
    maxBytes=MAX_LOG_SIZE,
    backupCount=BACKUP_COUNT,
    encoding='UTF-8'
)
file_handler.setFormatter(logging.Formatter('%(asctime)s %(levelname)-8s' + ' ' + LOG_FORMAT, datefmt=LOG_TIME_FORMAT))

global_config = {}
if os.path.exists(GLOBAL_CONFIG_PATH):
    try:
        with open(file=GLOBAL_CONFIG_PATH, mode='r', encoding='UTF-8') as f:
            global_config = yaml.safe_load(f)
        file_log_level: str = global_config.get('file_log_level')
        console_log_level: str = global_config.get('console_log_level')
        if via_log_level(log_level=file_log_level, param_name='file_log_level', default_level=logging.INFO):
            FILE_LOG_LEVEL: int = logging.getLevelName(file_log_level)
        if via_log_level(log_level=console_log_level, param_name='console_log_level', default_level=logging.WARNING):
            CONSOLE_LOG_LEVEL: int = logging.getLevelName(console_log_level)
    except Exception:  # noqa.
        pass

if TEST_LEVEL:
    if TEST_LEVEL in TestLevel.console_debug_levels():
        CONSOLE_LOG_LEVEL = min(CONSOLE_LOG_LEVEL, logging.DEBUG)
    elif TEST_LEVEL in TestLevel.console_info_levels():
        CONSOLE_LOG_LEVEL = min(CONSOLE_LOG_LEVEL, logging.INFO)
    if TEST_LEVEL in TestLevel.file_debug_levels():
        FILE_LOG_LEVEL = min(FILE_LOG_LEVEL, logging.DEBUG)
    elif TEST_LEVEL in TestLevel.file_info_levels():
        FILE_LOG_LEVEL = min(FILE_LOG_LEVEL, logging.INFO)

file_handler.setLevel(logging.getLevelName(FILE_LOG_LEVEL))
file_handler.addFilter(CallerFilter())
# 配置日志终端记录器(控制台输出)
console_handler = RichHandler(
    level=CONSOLE_LOG_LEVEL,  # 控制台只显示WARNING及以上级别。
    console=console,
    rich_tracebacks=True,
    show_path=False,
    omit_repeated_times=True,
    log_time_format=LOG_TIME_FORMAT
)
console_handler.addFilter(CallerFilter())
# 配置日志记录器(根记录器设置为最低级别 DEBUG)
logging.basicConfig(
    level=logging.DEBUG,  # 根记录器设置为DEBUG,允许所有日志通过。
    format=LOG_FORMAT,
    datefmt=LOG_TIME_FORMAT,
    handlers=[
        console_handler,  # 控制台:WARNING+
        file_handler  # 文件:INFO+
    ]
)

# 定向到该输出端显示全部的等级(含console_info、file_info、debug、console_debug、file_debug)不附加静默过滤器,使pyrogram日志也能完整显示,其余默认等级(如info双端)仍按原逻辑过滤。
if CONSOLE_LOG_LEVEL > logging.DEBUG and TEST_LEVEL not in TestLevel.console_show_all_levels():
    console_handler.addFilter(PyrogramQuietFilter())
if FILE_LOG_LEVEL > logging.DEBUG and TEST_LEVEL not in TestLevel.file_show_all_levels():
    file_handler.addFilter(PyrogramQuietFilter())
log = logging.getLogger('rich')

__all__ = [
    'TestLevel',
    'LOG_TIME_FORMAT',
    'LOG_FORMAT',
    'LOG_PATH',
    'MAX_LOG_SIZE',
    'BACKUP_COUNT',
    'CallerFilter',
    'PyrogramQuietFilter',
    'via_log_level',
    'get_test_level',
    'console',
    'FILE_LOG_LEVEL',
    'CONSOLE_LOG_LEVEL',
    'TEST_LEVEL',
    'file_handler',
    'console_handler',
    'global_config',
    'log',
]
