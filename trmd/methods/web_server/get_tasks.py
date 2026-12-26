# coding=UTF-8
# Author:Gentlesprite
# Software:PyCharm
# File:get_tasks.py
from trmd.stdio import MetaData


class GetTasks:
    def get_tasks(self) -> list:
        """读取进度条中正在进行的任务。"""
        tasks: list = []
        for task in self.downloader.pb.progress.tasks:
            item: dict = {
                'id': task.id,
                'type': str(task.description),
                'channel': str(task.fields.get('channel', '')) or self.UNGROUPED,
                'channel_name': self.format_channel(str(task.fields.get('channel', ''))),
                'filename': str(task.fields.get('fullname') or task.fields.get('filename', '')),
                'info': str(task.fields.get('info', '')),
                'completed': int(task.completed),
                'total': int(task.total) if task.total else 0,
                'percent': round(task.percentage, 1),
                'speed': f'{MetaData.suitable_units_display(task.speed)}/s' if task.speed else '',
                'speed_value': task.speed if task.speed else 0,
                'remaining': self.format_seconds(task.time_remaining)
            }
            tasks.append(item)
        return tasks
