# coding=UTF-8
# Author:Gentlesprite
# Software:PyCharm
# File:parse_queue_message.py
from typing import Union

from trmd import log
from trmd.language import _
from trmd.path_tool import split_path
from trmd.stdio import MetaData
from trmd.utils import get_message_dtype


class ParseQueueMessage:
    def parse_queue_message(self, item: dict) -> dict:
        """解析排队消息的名称、大小与日期。"""
        message = item.get('message')
        result: dict = {'name': _('Message ') + str(getattr(message, 'id', '')), 'size': '', 'size_byte': 0, 'date': ''}
        try:
            result['date'] = str(getattr(message, 'date', '') or '')
            if self.downloader is None:
                return result
            dtype: Union[str, None] = get_message_dtype(message, self.downloader.user_config.download_type)
            if dtype:
                file_size: int = getattr(getattr(message, dtype), 'file_size', 0)
                result['name'] = str(
                    split_path(self.downloader.get_temp_file_path(message, dtype)).get('file_name'))
                result['size'] = MetaData.suitable_units_display(file_size)
                result['size_byte'] = file_size
        except Exception as e:
            log.debug(_('Error parsing queued messages due to "{error}"').format(error=e))
        return result
