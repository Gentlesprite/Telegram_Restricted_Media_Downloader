# coding=UTF-8
# Author:Gentlesprite
# Software:PyCharm
# File:add_upload_task.py
import asyncio

from functools import partial

from trmd import console
from trmd.language import _
from trmd.types import UploadTask
from trmd.stdio import MetaData
from trmd.path_tool import split_path
from trmd.utils import truncate_display_filename
from trmd.enums import UploadStatus


class AddUploadTask:
    async def add_upload_task(
            self,
            upload_task: UploadTask
    ):
        file_path = upload_task.file_path
        # 同一本地文件已在上传中:
        # 等待主导任务完成,复用其已上传的媒体引用直接发往本任务频道,避免重复上传与源文件删除竞争。
        if file_path in UploadTask.UPLOADING_KEYS:
            entry = UploadTask.UPLOADING_KEYS[file_path]
            await entry['event'].wait()
            # 等待主导任务期间可能被网页取消:此时不能复用其媒体发出,也不能继续注册为新的主导任务。
            if upload_task.status == UploadStatus.CANCELLED:
                return
            if (
                    entry['success']
                    and entry['media'] is not None
                    and not (upload_task.is_media_group and upload_task.send_as_media_group)
            ):  # 媒体组任务禁止复用,避免把同组其它成员错配到本任务频道;单文件与/upload任务可复用。
                return await self.reuse_upload(upload_task, entry['media'])  # reuse_upload不写入上传记录,网页面板会少一条该任务的上传记录。
            UploadTask.UPLOADING_KEYS.pop(file_path, None)  # 主导任务失败,或本任务为媒体组(避免错组):本任务转为新的主导任务重新上传。
        # 成为该文件的主导上传任务,登记以便后续同文件任务复用。
        UploadTask.UPLOADING_KEYS[file_path] = {
            'event': asyncio.Event(),
            'media': None,
            'success': False
        }
        file_size = upload_task.file_size
        # 全局暂停时不占用上传名额,等待恢复后再继续;名额满时按原逻辑等待空位。
        while True:
            if upload_task.status == UploadStatus.CANCELLED:
                # 上面已登记UPLOADING_KEYS,提前退出必须配平,否则后续同文件任务永久等在这个event上。
                entry = UploadTask.UPLOADING_KEYS.get(file_path)
                if entry is not None:
                    entry['success'] = False
                    entry['event'].set()
                    UploadTask.UPLOADING_KEYS.pop(file_path, None)
                return
            if self.downloader.is_paused:
                await self.pause_event.wait()
                continue
            if self.current_task_num >= self.downloader.user_config.max_upload_task:  # v1.0.7 增加上传任务数限制。
                await self.event.wait()
                self.event.clear()
                continue
            break
        upload_task.status = UploadStatus.UPLOADING
        console.log(_('「📤Upload task」[Resume]:"{file}".').format(file=file_path)) if upload_task.file_part else None
        format_file_size: str = MetaData.suitable_units_display(file_size)
        upload_file_name: str = split_path(file_path).get('file_name') or ''
        task_id = self.pb.progress.add_task(
            description='📤',
            channel=str(upload_task.chat_id) if upload_task.chat_id else '',
            filename=truncate_display_filename(upload_file_name),
            fullname=upload_file_name,  # 完整文件名供网页面板展示,filename按终端宽度截断仅供终端显示。
            info=f'0.00B/{format_file_size}',
            total=file_size
        )
        upload_task.task_id = task_id  # 记录进度条任务ID,网页面板据此关联该上传任务的实时进度。
        _task = self.loop.create_task(
            self.resume_upload(
                upload_task=upload_task,
                progress=self.pb.upload,
                progress_args=(
                    self.pb.progress,
                    task_id,
                    upload_task
                )
            )
        )
        upload_task._task_handle = _task  # 复用实例属性保存句柄,网页取消时直接cancel。
        _task.add_done_callback(
            partial(
                self.upload_complete_callback,
                upload_task,
                task_id
            )
        )

        if _task:
            self.current_task_num += 1
            MetaData.print_current_task_num(
                prompt=_('[Current upload tasks]'),
                num=self.current_task_num
            )
            await _task
