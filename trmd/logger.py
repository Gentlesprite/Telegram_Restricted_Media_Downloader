# coding=UTF-8
# Author:Gentlesprite
# Software:PyCharm
# File:logger.py
import os
import sys
import logging

from logging.handlers import RotatingFileHandler

import yaml

from rich.console import Console
from rich.logging import RichHandler

from trmd.language import _
from trmd.constants import (
    LOG_TIME_FORMAT,
    LOG_FORMAT,
    LOG_PATH,
    MAX_LOG_SIZE,
    BACKUP_COUNT,
    GLOBAL_CONFIG_PATH,
    PROJECT_PATH,
    APPDATA_PATH,
    TestLevel
)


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


class CallerFilter(logging.Filter):
    """为日志记录补充上层调用者信息,格式为"模块名.函数名"。"""

    def filter(self, record: logging.LogRecord) -> bool:
        try:
            rel_path: str = os.path.relpath(record.pathname, PROJECT_PATH)
            module_path: str = os.path.splitext(rel_path)[0].replace(os.sep, '.')
        except Exception:  # noqa.
            module_path: str = record.module
        # 先写入默认值,保证后续任何分支返回时格式化字段都完整。
        # 若缺失字段,格式化日志时会抛出"Formatting field not found in record"(如在函数外直接调用日志)。
        record.name_part = '' if record.name == 'rich' else f'{record.name}:'
        record.caller_name = ''  # 没有上层调用者时留空,连分隔符一起省略。
        record.file_func = f'{module_path}.{record.funcName}'
        frame = sys._getframe(1)
        # 回溯到实际调用日志的帧(record的pathname与lineno即为其位置)。
        while frame is not None:
            if frame.f_code.co_filename == record.pathname and frame.f_lineno == record.lineno:
                break
            frame = frame.f_back
        caller_frame = frame.f_back if frame is not None else None
        if caller_frame is None:  # 在模块顶层等没有上层调用者的位置记录日志。
            return True
        func_name: str = caller_frame.f_code.co_name
        # 项目内的调用者显示完整模块名,第三方与标准库仅显示函数名,避免名称过长导致换行。
        if caller_frame.f_code.co_filename.startswith(PROJECT_PATH):
            record.caller_name = f'{caller_frame.f_globals.get("__name__", "")}.{func_name}:'
        else:
            record.caller_name = f'{func_name}:'
        return True


class PyrogramQuietFilter(logging.Filter):
    """按记录名与调用者命名空间屏蔽pyrogram的INFO/DEBUG日志。"""
    PYROGRAM_LOGGERS = (
        'pyrogram.client',
        'pyrogram.crypto',
        'pyrogram.session',
        'pyrogram.connection',
        'pyrogram.dispatcher',
        'pyrogram.methods.advanced.invoke',
        'trmd.client.invoke'
    )

    def filter(self, record: logging.LogRecord) -> bool:
        caller_name: str = getattr(record, 'caller_name', '')
        file_func: str = getattr(record, 'file_func', '')
        for name in PyrogramQuietFilter.PYROGRAM_LOGGERS:
            if (record.name == name
                    or record.name.startswith(name + '.')
                    or caller_name == name + ':'
                    or caller_name.startswith(name + '.')
                    or file_func == name
                    or file_func.startswith(name + '.')):
                if record.levelno < logging.WARNING:
                    return False
                break
        return True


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
