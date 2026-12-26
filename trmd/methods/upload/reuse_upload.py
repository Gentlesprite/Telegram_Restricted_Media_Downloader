# coding=UTF-8
# Author:Gentlesprite
# Software:PyCharm
# File:reuse_upload.py
from trmd import log
from trmd.language import _
from trmd.types import UploadTask
from trmd.enums import UploadStatus


class ReuseUpload:
    async def reuse_upload(
            self,
            upload_task: UploadTask,
            media
    ):
        """复用主导任务已上传的媒体引用,直接发往本任务频道,避免重复上传与源文件删除竞争。"""
        upload_task.status = UploadStatus.UPLOADING
        try:
            await self.send_media(media, upload_task)
        except Exception as e:  # send_media 自身吞异常,此处仅为兜底。
            log.error(_('[Reuse upload] Failed to send due to "{error}"').format(
                error=e
            ), exc_info=True)
            upload_task.status = UploadStatus.FAILURE
            upload_task.error_msg = str(e)
            return None
        # send_media 内部只记录日志不抛异常,故以其是否把状态置为 SENT 判定成败。
        if upload_task.status != UploadStatus.SENT:
            upload_task.status = UploadStatus.FAILURE
            upload_task.error_msg = _('Failed to send by reusing uploaded media. See the log for details.')
            log.error(_('[Reuse upload] "{file_path}" failed to send.').format(file_path=upload_task.file_path))
            return None
        # 不做 UploadTask.TASKS.discard:与正常上传一致地保留在任务集中,供网页面板与统计表展示。
        return None
