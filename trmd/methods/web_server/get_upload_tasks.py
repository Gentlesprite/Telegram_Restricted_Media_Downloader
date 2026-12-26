# coding=UTF-8
# Author:Gentlesprite
# Software:PyCharm
# File:get_upload_tasks.py
from typing import Union

from trmd import log
from trmd.language import _
from trmd.stdio import MetaData
from trmd.types import UploadTask
from trmd.enums import UploadStatus


class GetUploadTasks:
    def get_upload_tasks(self, tasks: Union[list, None] = None) -> list:
        """获取上传任务的概要信息,并按进度条任务ID补全上传进度。"""
        result: list = []
        live: dict = {}
        for item in tasks if tasks is not None else self.get_tasks():
            live[item.get('id')] = item
        try:
            for task in list(UploadTask.TASKS):
                status = getattr(task.status, 'value', task.status)
                done: bool = status in (UploadStatus.SUCCESS, UploadStatus.SENT)
                progress: dict = live.get(getattr(task, 'task_id', None)) or {}
                size: str = MetaData.suitable_units_display(task.file_size)
                info: str = progress.get('info', '')
                if not info and done:
                    info = f'{size}/{size}'  # 进度条任务已在完成时移除,用文件自身大小回填。
                result.append({
                    'file': task.file_name,
                    'path': task.file_path,
                    'chat': self.format_channel(str(task.chat_id)) if task.chat_id else self.UNGROUPED,
                    'channel': str(task.chat_id) if task.chat_id else self.UNGROUPED,
                    'size': size,
                    'size_byte': int(task.file_size),
                    'status': str(status),
                    'state': str(status),  # 原始状态,供网页面板区分上传中、已完成、失败。
                    'task_id': getattr(task, 'task_id', None),
                    'completed': progress.get('completed', task.file_size if done else 0),
                    'percent': progress.get('percent', 100.0 if done else 0.0),
                    'info': info,
                    'speed': progress.get('speed', ''),
                    'speed_value': progress.get('speed_value', 0),
                    'remaining': progress.get('remaining', ''),
                    'error': task.error_msg if task.error_msg else ''
                })
        except Exception as e:
            log.debug(_('Error getting upload tasks due to "{error}"').format(error=e))
        return result
