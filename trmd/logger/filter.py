# coding=UTF-8
# Author:Gentlesprite
# Software:PyCharm
# File:filter.py
import os
import sys
import logging

from trmd import PROJECT_PATH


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
