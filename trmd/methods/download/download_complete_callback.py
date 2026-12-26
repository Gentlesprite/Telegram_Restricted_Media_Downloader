# coding=UTF-8
# Author:Gentlesprite
# Software:PyCharm
# File:download_complete_callback.py
import os

from functools import partial

from typing import Union

from trmd import console
from trmd.language import _
from trmd.types import DownloadTask
from trmd.stdio import MetaData
from trmd.utils import (
    save_message_entities,
    normalize_msgid
)
from trmd.path_tool import safe_delete
from trmd.enums import (
    DownloadStatus,
    SaveDirectoryPrefix
)


class DownloadCompleteCallback:
    @DownloadTask.on_complete
    def download_complete_callback(
            self,
            sever_file_size,
            temp_file_path,
            link,
            message,
            file_name,
            retry_count,
            file_id,
            format_file_size,
            task_id,
            with_upload,
            diy_download_type,
            _future
    ):
        # 下载结束(成功/跳过/失败/取消)后释放该消息的占用标记,允许其他任务继续处理同一条消息。
        dl_key = DownloadTask.download_key(message)
        if dl_key is not None:
            DownloadTask.DOWNLOADING_KEYS.discard(dl_key)
        download_task: Union[DownloadTask, None] = DownloadTask.get(link)
        if download_task is not None:
            download_task.remove_item(message_id=message.id)  # 处理完毕,从队列中移除。
        # 网页取消:成员状态已在请求时置CANCELLED,此处只做计数与进度条收尾,不判定成功也不重试。
        if DownloadTask.is_cancelled(message, message.id):
            DownloadTask.clear_cancel_keys(message, message.id)
            # 协程被直接cancel时不会走到resume_download末尾的清理,此处统一删除未完成缓存。
            safe_delete(f'{temp_file_path}.temp')
            if task_id is not None:
                self.decrease_task_num()
                self.event.set()
                self.pb.progress.remove_task(task_id=task_id)
                self.queue.task_done()  # 与排队下载任务的queue.get配对,跳过路径未入队不能调用。
            return None, None
        if task_id is None:
            if retry_count == 0:
                console.log(
                    _('「📥Download task」[Already exists]:"{file}"').format(file=_future)
                )
                console.log(_(
                    '「📥Download task」[File]:"{file}",[Size]:{size},[Type]:{type},[Status]:Skipped.'
                ).format(
                    file=file_name,
                    size=format_file_size,
                    type=_(normalize_msgid(self.get_file_type(message, file_name, DownloadStatus.SKIP)))
                ), style='#e6db74')
                if download_task is not None:
                    download_task.update_member(  # 文件已存在,标记为跳过。
                        message_id=message.id,
                        status=DownloadStatus.SKIP,
                        name=file_name,
                        size=format_file_size,
                        size_byte=sever_file_size,
                        date=str(getattr(message, 'date', '') or '')
                    )
                self.storage_download(
                    message=message,
                    link=link,
                    file_name=file_name,
                    file_size=sever_file_size,
                    status=DownloadStatus.SKIP
                )
                if self.uploader:
                    if with_upload and isinstance(with_upload, dict):
                        with_upload['message_id'] = message.id
                        with_upload['media_group'] = message.get_media_group() if getattr(message, 'media_group_id', False) else None  # @formatter:off
                        with_upload['caption'] = getattr(message, 'caption', None)
                        with_upload['caption_entities'] = getattr(message, 'caption_entities', None)
                        self.uploader.download_upload(
                            with_upload=with_upload,
                            file_path=os.path.join(self.env_save_directory(message), file_name)
                        )
        else:
            self.decrease_task_num()
            self.event.set()  # v1.3.4 修复重试下载被阻塞的问题。
            if self._check_download_finish(
                    message=message,
                    sever_file_size=sever_file_size,
                    temp_file_path=temp_file_path,
                    save_directory=self.env_save_directory(message),
                    with_move=True
            ):
                try:
                    if SaveDirectoryPrefix.MESSAGE_ID_WITH_ENTITIES in self.user_config.save_directory:
                        save_message_entities(
                            message, self.env_save_directory(message), self.media_group_ids_cache)
                    MetaData.print_current_task_num(
                        prompt=_('[Current download tasks]'),
                        num=self.current_task_num
                    )
                    if download_task is not None:
                        download_task.clear_error(key=file_name)  # 下载成功(含重试成功),清除该文件此前的失败记录。
                        download_task.remove_fail(message_id=message.id)
                        download_task.update_member(
                            message_id=message.id,
                            status=DownloadStatus.SUCCESS,
                            name=file_name,
                            size=format_file_size,
                            size_byte=sever_file_size,
                            date=str(getattr(message, 'date', '') or '')
                        )
                    self.storage_download(
                        message=message,
                        link=link,
                        file_name=file_name,
                        file_size=sever_file_size,
                        status=DownloadStatus.SUCCESS
                    )
                    if self.uploader:
                        if with_upload and isinstance(with_upload, dict):
                            with_upload['message_id'] = message.id
                            with_upload['media_group'] = message.get_media_group() if getattr(message, 'media_group_id', False) else None  # @formatter:off
                            with_upload['caption'] = getattr(message, 'caption', None)
                            with_upload['caption_entities'] = getattr(message, 'caption_entities', None)
                            self.uploader.download_upload(
                                with_upload=with_upload,
                                file_path=os.path.join(self.env_save_directory(message), file_name)
                            )
                finally:
                    self.queue.task_done()  # 收尾(实体落盘/上传/状态更新)即使出错也必配平,杜绝 queue.join() 卡死。
            else:
                # 用任务锁定的重试上限判定(download_task为None时回退当前配置),避免运行中修改重试次数让正在重试的任务按新上限被判死。
                _max_retry = getattr(download_task, 'max_retry', None) or self.user_config.max_download_retries
                if retry_count < _max_retry:
                    retry_count += 1
                    # 无链接消息的link是纯数字id,无法作为链接重新解析,重试时改用message对象重新入队。
                    retry_ids = message if link.isdigit() else link  # v2.1.9 修复无链接（纯数字）消息无法重试的问题。
                    DownloadTask.PENDING_ENQUEUE.add(retry_ids) if isinstance(retry_ids, str) else None
                    task = self.loop.create_task(
                        self.create_download_task(
                            message_ids=retry_ids,
                            retry={'id': file_id, 'count': retry_count, 'link': link},
                            with_upload=with_upload,
                            diy_download_type=diy_download_type
                        )
                    )
                    self.pending_retry_tasks.add(task)  # 登记待执行的重试任务,防止主循环提前退出。
                    task.add_done_callback(
                        partial(
                            self._retry_call,
                            _('[Re-download]:"{file}",[Retry times]:{retry}/{max_retry}.').format(
                                file=file_name,
                                retry=retry_count,
                                max_retry=_max_retry
                            )
                        )
                    )
                else:
                    _error = _('(Maximum retries reached: {_max_retry})').format(_max_retry=_max_retry)
                    console.log(
                        _('「📥Download task」[File]:"{file}",[Size]:{size},[Type]:{type},[Status]:Failure{error}').format(
                            file=file_name,
                            size=format_file_size,
                            type=_(
                                normalize_msgid(self.get_file_type(message, file_name, DownloadStatus.FAILURE))),
                            error=_error
                        )
                    )
                    download_task.set_error(key=file_name, value=_error)
                    download_task.add_fail(message_id=message.id)  # 重试耗尽,记录为彻底失败,不再计入排队数量。
                    download_task.update_member(
                        message_id=message.id,
                        status=DownloadStatus.FAILURE,
                        name=file_name,
                        size=format_file_size,
                        size_byte=sever_file_size
                    )
                    self.storage_download(
                        message=message,
                        link=link,
                        file_name=file_name,
                        file_size=sever_file_size,
                        status=DownloadStatus.FAILURE,
                        error_msg=_error
                    )
                    self.bot_task_link.discard(link)
                    self.queue.task_done()
                link, file_name = None, None
            self.pb.progress.remove_task(task_id=task_id)
        return link, file_name
