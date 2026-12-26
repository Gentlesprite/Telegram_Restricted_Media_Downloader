# coding=UTF-8
# Author:Gentlesprite
# Software:PyCharm
# File:upload_complete_callback.py
import os
import asyncio

from trmd import log
from trmd.language import _
from trmd.types import UploadTask
from trmd.stdio import MetaData
from trmd.path_tool import safe_delete
from trmd.enums import UploadStatus


class UploadCompleteCallback:
    def upload_complete_callback(
            self,
            upload_task,
            task_id,
            _future
    ):
        try:
            __ = _future.result()
        except (asyncio.CancelledError, Exception) as e:
            self.current_task_num -= 1
            self.pb.progress.remove_task(task_id=task_id)
            self.event.set()
            # 主导任务失败:通知等待者并清理,使后续同文件任务可重新上传。
            entry = UploadTask.UPLOADING_KEYS.get(upload_task.file_path)
            if entry is not None:
                entry['success'] = False
                entry['event'].set()
            UploadTask.UPLOADING_KEYS.pop(upload_task.file_path, None)
            if isinstance(e, asyncio.CancelledError):
                # 网页取消时已由request_cancel置CANCELLED,此处不重复赋值、不登记记录。
                pass
            else:
                self.storage_upload(
                    upload_task=upload_task,
                    status=UploadStatus.FAILURE,
                    error_msg=upload_task.error_msg or str(e) or _('Upload failed.')
                )
            log.info(e)
            return
        file_path: str = upload_task.file_path
        self.current_task_num -= 1
        self.pb.progress.remove_task(task_id=task_id)
        # 成功后保留 UPLOADING_KEYS 条目(含已上传媒体引用),供等待中的同文件任务复用;
        # 源文件删除仅由主导任务执行,复用任务不重复删除。
        if upload_task.file_size < 10 * 1024 * 1024:
            if not safe_delete(os.path.join(UploadTask.DIRECTORY_NAME, f'{upload_task.sha256}.json')):
                log.warning(_('Failed to delete the upload cache manager file for "{file_name}".').format(
                    file_name=os.path.basename(file_path)
                ))
            else:
                log.info(_('Successfully deleted the upload cache manager file for "{file_name}".').format(
                    file_name=os.path.basename(file_path)
                ))
        self.event.set()
        safe_delete(file_path) if upload_task.with_delete else None
        upload_task.status = UploadStatus.SUCCESS
        self.storage_upload(upload_task=upload_task, status=UploadStatus.SUCCESS)
        MetaData.print_current_task_num(
            prompt=_('[Current upload tasks]'),
            num=self.current_task_num
        )
