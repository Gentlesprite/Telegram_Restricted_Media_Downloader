# coding=UTF-8
# Author:Gentlesprite
# Software:PyCharm
# File:progress_bar.py
from rich.progress import (
    Progress,
    BarColumn,
    TextColumn,
    SpinnerColumn,
    TimeRemainingColumn,
    TransferSpeedColumn
)

from trmd import console
from trmd.utils import get_terminal_width
from trmd.stdio.meta_data import MetaData


class ProgressBar:
    def __init__(self):
        self.progress = Progress(
            SpinnerColumn(),
            TextColumn('[progress.description]{task.description} [bold blue]{task.fields[filename]}', justify='right'),
            BarColumn(bar_width=max(int(get_terminal_width() * 0.2), 1)),
            '[progress.percentage]{task.percentage:>3.1f}%',
            TextColumn('•', style='dim'),
            '[bold green]{task.fields[info]}',
            TextColumn('•', style='dim'),
            TransferSpeedColumn(),
            TextColumn('•', style='dim'),
            TimeRemainingColumn(),
            console=console
        )

    @staticmethod
    def download(current, total, progress, task_id) -> None:
        progress.update(
            task_id,
            completed=current,
            info=f'{MetaData.suitable_units_display(current)}/{MetaData.suitable_units_display(total)}',
            total=total
        )

    @staticmethod
    def upload(current, total, progress, task_id, upload_manager) -> None:
        upload_manager.update_file_part(
            file_part=current // (512 * 1024)
        )
        progress.update(
            task_id,
            completed=current,
            info=f'{MetaData.suitable_units_display(current)}/{MetaData.suitable_units_display(total)}',
            total=total
        )

    @staticmethod
    def bot(completed, total, display_width=20):
        if total == 0:
            return '░' * display_width
        if completed > total:
            completed = total
        ratio = completed / total
        completed_bars = int(ratio * display_width)
        remaining_bars = display_width - completed_bars
        return '█' * completed_bars + '░' * remaining_bars
