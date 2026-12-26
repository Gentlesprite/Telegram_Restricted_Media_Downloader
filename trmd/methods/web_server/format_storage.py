# coding=UTF-8
# Author:Gentlesprite
# Software:PyCharm
# File:format_storage.py
import datetime

from trmd.language import _
from trmd.stdio import MetaData
from trmd.storage import (
    StorageType,
    TRMDStorage
)
from trmd.utils import (
    ChatInfo,
    parse_chat_id,
    normalize_msgid
)
from trmd.methods.web_server.base import WebBase


class FormatStorage:
    @staticmethod
    def format_storage(storage: TRMDStorage) -> dict:
        """格式化网页记录的展示信息,频道列优先取记录里的标题,与下载板块的"标题(ID)"样式一致。上传记录的扩展名统一转为小写,避免同一后缀因大小写不同在筛选面板中显示为多项。"""
        chat_id: str = str(storage.chat_id) if storage.chat_id is not None else ''
        display_id: str = parse_chat_id(storage.link, chat_id)
        chat_name: str = storage.chat_name or ChatInfo.get(display_id)
        return {
            'storage_id': storage.storage_id,
            'storage_type': storage.storage_type,
            'channel': chat_id,
            'chat': f'{chat_name}({display_id})' if chat_name and display_id else (display_id or WebBase.UNGROUPED),
            'message_id': storage.message_id if storage.message_id is not None else '',
            'file': storage.file_name,
            'path': storage.file_path,
            'size': MetaData.suitable_units_display(storage.file_size),
            'size_byte': storage.file_size,
            'type': _(normalize_msgid(
                storage.file_type)) if storage.storage_type == StorageType.DOWNLOAD else storage.file_type.lower(),
            'status': _(normalize_msgid(storage.status)),
            'state': storage.status,
            'error': storage.error_msg,
            'link': storage.link,
            'time': datetime.datetime.fromtimestamp(storage.finish_time).strftime(
                '%Y-%m-%d %H:%M:%S') if storage.finish_time else ''
        }
