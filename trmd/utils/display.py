# coding=UTF-8
# Author:Gentlesprite
# Software:PyCharm
# File:display.py
import os

from typing import (
    Any,
    Tuple,
    List,
    Union
)

import pyrogram

from rich.text import Text

from trmd.language import _


def get_terminal_width() -> int:
    terminal_width: int = 120
    try:
        terminal_width: int = os.get_terminal_size().columns
    except OSError:
        pass
    return terminal_width


def truncate_display_filename(file_name: str) -> Text:
    terminal_width: int = get_terminal_width()
    max_width: int = max(int(terminal_width * 0.3), 1)
    text = Text(file_name)
    text.truncate(
        max_width=max_width,
        overflow='ellipsis'
    )
    return text


def flip_emoji(
        current: str,
        advanced: bool,
        emoji: Tuple[str, str]
) -> str:
    a, b = emoji
    if advanced:
        return b if current == a else a
    return current


def safe_message(text: str, max_length: int = 3969) -> List[str]:
    if len(text) <= max_length:
        return [text]
    else:
        part1 = text[:max_length]
        part2 = text[max_length:]
        return [part1] + safe_message(part2, max_length)


def rich_text(text: str) -> Union[str, list]:
    """将文本中的反引号代码标记转换为等宽富文本。"""
    if not isinstance(text, str) or '`' not in text:
        return text
    parts = []
    for index, segment in enumerate(text.split('`')):
        if segment:
            parts.append(
                pyrogram.types.RichTextCode(segment) if index % 2 else segment
            )
    return parts


def format_limited_text(
        items: Any,
        limit: int = 200,
        unit: str = _('Item'),
        separator: str = ','
) -> str:
    """把任意字符串序列拼接成提示文本,超长时截断并标注总数。

    用于消息文本里的可变长字段(话题id、匹配关键词等),避免整条消息超过
    Telegram的4096字符上限导致edit_text抛MessageTooLong;截断只影响显示,
    不影响配置本身与下载过滤。
    """
    values: List[str] = [str(item) for item in items]
    if not values:
        return ''
    full: str = separator.join(values)
    if len(full) <= limit:
        return full
    parts: List[str] = []
    length: int = 0
    for value in values:
        cost: int = len(value) + (len(separator) if parts else 0)
        if length + cost > limit:
            break
        parts.append(value)
        length += cost
    return _('{preview}... {count} {unit} in total').format(preview=separator.join(parts), count=len(values), unit=unit)


def normalize_msgid(value: str) -> str:  # noqa.
    """把内部key规范成可翻译的msgid:下划线转空格、首字母大写。"""  # noqa.
    try:
        return value.replace('_', ' ').capitalize()
    except Exception:  # noqa.
        return str(value)
