# coding=UTF-8
# Author:Gentlesprite
# Software:PyCharm
# File:get_summary.py
from typing import Union

from trmd.stdio import MetaData
from trmd.enums import DownloadStatus
from trmd.methods.web_server.format_seconds import FormatSeconds


class GetSummary:
    @staticmethod
    def get_summary(links: list, tasks: list) -> dict:
        """汇总所有任务的总体进度。

        总量取未失败成员的字节之和(包含排队、已完成、跳过),
        而不是只统计正在下载的任务,避免总进度随着任务开始下载而不断变大;
        彻底失败(重试耗尽)的成员不再计入总量,避免进度被永久拉低。

        Args:
            links: get_link_progress返回的链接进度。
            tasks: 进度条中正在下载的任务。

        Returns:
            dict: 总体进度。
        """
        live: dict = {task.get('id'): task for task in tasks}
        completed: int = 0
        total: int = 0
        speed: float = 0.0
        for link in links:
            for member in link.get('queue') or []:
                state: str = str(member.get('state') or '')
                note: str = str(member.get('note') or '')
                if state in (DownloadStatus.FAILURE, DownloadStatus.CANCELLED):
                    continue  # 彻底失败与主动取消的成员不再计入总量与速度,避免进度被拉低或无法归零。
                if state == DownloadStatus.SKIP and note:
                    continue  # 不支持或被忽略的类型(已取消)的跳过成员不再计入总量,因为它们本就不会被下载;文件已存在(已下载)的跳过不带note,仍计入总量。
                size: int = int(member.get('size_byte') or 0)
                total += size
                if state in (DownloadStatus.SUCCESS, DownloadStatus.SKIP):
                    completed += size
                    continue
                if state == DownloadStatus.DOWNLOADING:
                    completed += int(live.get(member.get('task_id'), {}).get('completed') or 0)
        for task in tasks:
            speed += task.get('speed_value', 0)
        remaining: Union[float, None] = None
        if speed and total > completed:
            remaining: Union[float, None] = (total - completed) / speed
        return {
            'completed': completed,
            'total': total,
            'percent': round(completed / total * 100, 1) if total else 0.0,
            'info': f'{MetaData.suitable_units_display(completed)}/{MetaData.suitable_units_display(total)}',
            'speed': f'{MetaData.suitable_units_display(speed)}/s' if speed else '',
            'remaining': FormatSeconds.format_seconds(remaining)
        }
