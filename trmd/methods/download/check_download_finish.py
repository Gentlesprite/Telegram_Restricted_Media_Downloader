# coding=UTF-8
# Author:Gentlesprite
# Software:PyCharm
# File:check_download_finish.py
import os

from typing import Union

import pyrogram

from trmd import (
    log,
    console
)
from trmd.language import _
from trmd.enums import DownloadStatus
from trmd.stdio import MetaData
from trmd.utils import normalize_msgid
from trmd.path_tool import (
    get_file_size,
    split_path,
    compare_file_size,
    move_to_save_directory
)


class CheckDownloadFinish:

    def _check_download_finish(
            self,
            message: pyrogram.types.Message,
            sever_file_size: int,
            temp_file_path: str,
            save_directory: str,
            with_move: bool = True
    ) -> bool:
        """检测文件是否下完。"""
        temp_ext: str = '.temp'
        local_file_size: int = get_file_size(file_path=temp_file_path, temp_ext=temp_ext)
        format_local_size: str = MetaData.suitable_units_display(local_file_size)
        format_sever_size: str = MetaData.suitable_units_display(sever_file_size)
        _file_path: str = os.path.join(save_directory, split_path(temp_file_path).get('file_name'))
        file_path: str = _file_path[:-len(temp_ext)] if _file_path.endswith(temp_ext) else _file_path
        if compare_file_size(a_size=local_file_size, b_size=sever_file_size):
            if with_move:
                result: str = move_to_save_directory(
                    temp_file_path=temp_file_path,
                    save_directory=save_directory
                ).get('e_code')
                log.warning(result) if result is not None else None
            console.log(
                _('「📥Download task」[File]:"{file}",[Size]:{size},[Type]:{type},[Status]:Success.').format(
                    file=file_path,
                    size=format_local_size,
                    type=_(normalize_msgid(self.get_file_type(message, temp_file_path, DownloadStatus.SUCCESS)))
                ),
            )
            return True
        console.log(
            _('「📥Download task」[File]:"{file}",[Error size]:{size},[Actual size]:{actual_size},[Type]:{type},[Status]:Failure.').format(
                file=file_path,
                size=format_local_size,
                actual_size=format_sever_size,
                type=_(normalize_msgid(self.get_download_type(message, DownloadStatus.FAILURE)))
            )
        )
        return False
