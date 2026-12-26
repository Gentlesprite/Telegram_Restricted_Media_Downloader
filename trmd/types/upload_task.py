# coding=UTF-8
# Author:Gentlesprite
# Software:PyCharm
# File:upload_task.py
import os
import json
import math
import asyncio

from typing import (
    Union,
    Optional,
    Callable
)

import pyrogram

from trmd import (
    log,
    console
)
from trmd.language import _
from trmd.stdio import MetaData
from trmd.parser import PARSE_ARGS
from trmd.utils import (
    get_work_directory,
    normalize_msgid
)
from trmd.path_tool import (
    safe_delete,
    calc_sha256
)
from trmd.enums import (
    NoticeType,
    UploadStatus
)
from trmd.types.download_task import DownloadTask


class UploadTask:
    DIRECTORY_NAME: str = PARSE_ARGS.temp or os.path.join(get_work_directory(), 'temp')
    PART_SIZE: int = 512 * 1024
    TASKS: set = set()
    TASK_COUNTER: int = 0
    NOTIFY: Optional[Callable] = None
    # 正在上传中的本地文件路径 -> {'event': asyncio.Event, 'media': 已上传媒体的引用或None, 'success': bool}。
    # 用于同一文件并发上传时,后续任务等待主导任务完成后复用其已上传的媒体引用。
    # 直接发往自己的频道,避免重复上传与源文件删除竞争(源文件仅由主导任务删除)。
    UPLOADING_KEYS: dict = {}

    def __init__(
            self,
            chat_id: Union[str, int, None],
            file_path: str,
            file_id: int,
            file_size: int,
            file_part: Union[list],
            status: Union[UploadStatus, str],
            error_msg: Union[str, None] = None,
            with_delete: bool = False,
            media_group: Optional[asyncio.Task] = None,
            message_id: Optional[int] = None,
            send_as_media_group: bool = False,
            caption: Union[str, None] = None,
            caption_entities: Union[list, None] = None,
            owner: Union[int, None] = None
    ):
        UploadTask.TASKS.add(self)
        UploadTask.TASK_COUNTER += 1
        self.owner: Union[int, None] = owner  # 创建该任务的用户ID,用于「谁创建就通知谁」。
        self.chat_id: Union[str, int, None] = chat_id
        self.file_path: str = file_path
        self.file_name: str = os.path.basename(file_path)
        self.file_id: int = file_id
        self.file_size: int = file_size
        self.file_part: list = file_part
        self.status: Union[UploadStatus, str] = status
        self.error_msg: Union[str, None] = error_msg
        self.with_delete: bool = with_delete
        self.file_total_parts = int(math.ceil(file_size / UploadTask.PART_SIZE))
        self.__media_group: asyncio.Task = media_group
        self.message_id: Optional[int] = message_id
        self.send_as_media_group: bool = send_as_media_group
        self.caption: Union[str, None] = caption
        self.caption_entities: Union[list, None] = caption_entities
        self.sha256: str = calc_sha256(file_path=self.file_path)
        self.prompt: str = ''
        self.task_id: Union[int, None] = None  # 进度条任务ID,供网页面板关联上传进度。
        self._task_handle: Union[asyncio.Task, None] = None  # 上传协程句柄,网页取消时直接cancel打断等待。

    def __setattr__(self, name, value):
        if name.startswith('_'):
            super().__setattr__(name, value)
        else:
            if hasattr(self, name):
                old_value = getattr(self, name)
                if old_value != value:
                    super().__setattr__(name, value)
                    if name == 'status':
                        if value == UploadStatus.PENDING:
                            pass
                        elif value == UploadStatus.UPLOADING:
                            console.log(
                                _('「📤Upload task」[Channel]:"{chat_id}",[File]:"{file_path}",[Size]:{size},[Status]:Uploading.').format(
                                    chat_id=self.chat_id,
                                    file_path=self.file_path,
                                    size=MetaData.suitable_units_display(self.file_size)
                                ))
                        elif value == UploadStatus.SUCCESS:
                            more = ''
                            if self.send_as_media_group and self.is_media_group:
                                more += _('(Waiting for all media uploads to finish before sending as a media group)')
                            if self.with_delete:
                                more += _('(Local file deleted)')
                            console.log(
                                _('「📤Upload task」[Channel]:"{chat_id}",[File]:"{file_path}",[Size]:{size},[Status]:Success{more}.').format(
                                    chat_id=self.chat_id,
                                    file_path=self.file_path,
                                    size=MetaData.suitable_units_display(self.file_size),
                                    more=more
                                ))
                            self.notice(_('"{file_path}" ⬆️ "{chat_id}" upload completed.\n{more}').format(
                                file_path=self.file_path,
                                chat_id=self.chat_id,
                                more=more
                            ))
                        elif value == UploadStatus.SENT:
                            pass
                        elif value == UploadStatus.FAILURE:
                            log.error(
                                _('「📤Upload task」[Channel]:"{chat_id}",[File]:"{file_path}",[Size]:{size},[Reason]:"{error}",[Status]:{status}.').format(
                                    chat_id=self.chat_id,
                                    file_path=self.file_path,
                                    size=MetaData.suitable_units_display(self.file_size),
                                    error=self.error_msg,
                                    status=_(normalize_msgid(str(value)))
                                ))
                            self.notice(_('"{file_path}" ⬆️ "{chat_id}" upload failed.').format(
                                file_path=self.file_path,
                                chat_id=self.chat_id
                            ))
                    elif name == 'chat_id':
                        if value:
                            self.upload_manager_path: str = os.path.join(
                                UploadTask.DIRECTORY_NAME,
                                f'{self.sha256}.json'
                            )
                        os.makedirs(os.path.dirname(self.upload_manager_path), exist_ok=True)
                        self.load_json()
                    elif name == 'prompt':
                        self.notice(self.prompt)

            else:
                super().__setattr__(name, value)

    @property
    def is_media_group(self) -> bool:
        if self.__media_group:
            return True
        return False

    async def get_media_group(self) -> Union[pyrogram.types.List, None]:
        if self.is_media_group:
            return await self.__media_group

    def notice(self, message: str):
        if isinstance(self.NOTIFY, Callable):
            asyncio.create_task(
                self.NOTIFY(
                    message,
                    requester=self.owner,
                    notice_type=NoticeType.UPLOAD
                )
            )

    @property
    def complete_task(self) -> int:
        complete = []
        for task in UploadTask.TASKS:
            if task.status == UploadStatus.SUCCESS:
                complete.append(task)
        return len(complete)

    def save_json(self):
        with open(file=self.upload_manager_path, mode='w', encoding='UTF-8') as f:
            json.dump(
                obj={
                    'file_id': self.file_id,
                    'file_size': self.file_size,
                    'file_part': self.file_part,
                    'file_total_parts': self.file_total_parts
                },
                fp=f,
                ensure_ascii=False,
                indent=4
            )

    def load_json(self):
        if not os.path.exists(self.upload_manager_path):
            self.save_json()
            return
        with open(file=self.upload_manager_path, mode='r', encoding='UTF-8') as f:
            _json: dict = {}
            try:
                _json = json.load(f)
            except Exception as e:
                log.info(_('UploadManager json may be empty, regenerating due to "{error}"').format(
                    error=e
                ))
                safe_delete(self.upload_manager_path)
                self.save_json()
        self.file_id = _json.get('file_id', self.file_id)
        self.file_size = _json.get('file_size', self.file_size)
        self.file_part = _json.get('file_part', self.file_part)
        self.file_total_parts = _json.get('file_total_parts', self.file_total_parts)

    def update_file_part(self, file_part: int):
        if file_part not in self.file_part and file_part < self.file_total_parts:
            self.file_part.append(file_part)
            self.save_json()

    def reset_upload(self, file_id: int):
        """丢弃历史分片缓存,改用新的file_id重新上传全部分片。"""
        self.file_id = file_id
        self.file_part = []
        self.save_json()

    @classmethod
    def request_cancel(
            cls,
            chat_id: Union[str, int, None] = None,
            file_path: Union[str, None] = None
    ) -> int:
        """请求取消上传,返回实际取消的任务数。

        chat_id给出时取消该频道下全部上传,file_path给出时取消单个文件;两者均不给取消全部。
        排队中的任务直接置CANCELLED,上传中的任务同时cancel协程句柄打断分片上传。
        媒体组成员被取消后,send_media_group的计数与worker收集会自动跳过,不会卡死相册。
        """
        cancelled: int = 0
        for task in list(cls.TASKS):
            if task.status not in (UploadStatus.PENDING, UploadStatus.UPLOADING):
                continue
            if chat_id is not None and str(task.chat_id) != str(chat_id):
                continue
            if file_path is not None and task.file_path != file_path:
                continue
            task.status = UploadStatus.CANCELLED
            handle = task._task_handle
            if handle is not None and not handle.done():
                handle.cancel()
            cancelled += 1
        return cancelled

    @staticmethod
    def has_pending_media_group_tasks(
            message_ids: Optional[set] = None,
            origin_chat_id: Optional[int] = None
    ) -> bool:
        """检查是否还有PENDING/UPLOADING状态且属于媒体组的上传任务,或本媒体组成员仍在下载中。
        仅判断上传队列不足以判定媒体组是否已齐:某成员可能仍处于下载阶段、尚未生成上传任务,此时若判定为"无待处理"会提前发出不完整的相册,因此同时检查下载任务。
        链接解析阶段的消息在任务体系中不存在任何对象,故还需检查尚未入队的链接。
        Args:
            message_ids: 本媒体组成员的message_id集合。给出时只检查这些消息的下载状态,避免被无关的下载任务拖住;不给出则退化为全局检查。
            origin_chat_id: 原始频道ID,配合message_ids精确匹配下载占用键。
        """
        # 命令层还有链接未入队:这些成员尚未进入任务体系,与"没有待处理任务"是两回事,必须继续等待,
        # 否则媒体组会提前发出不完整的相册,迟到的成员再被单独发送。
        if DownloadTask.PENDING_ENQUEUE:
            return True
        for task in UploadTask.TASKS:
            if task.status in (UploadStatus.PENDING, UploadStatus.UPLOADING) and task.is_media_group:
                return True
        # 同时检查本媒体组成员是否仍在下载中(PENDING/DOWNLOADING),避免成员还在下载就被误判为已齐。
        if not message_ids:
            return DownloadTask.has_task()
        return DownloadTask.has_pending_message(message_ids=message_ids, chat_id=origin_chat_id)

    @staticmethod
    def get_media_group_task_count(message_ids: set) -> int:
        """获取指定media_group_id和message_ids列表中已创建的UploadTask数量。

        Args:
            message_ids: 需要检查的message_id集合。

        Returns:
            int: 已创建的UploadTask数量(排除已发送与已失败的任务)。
        失败任务(如超过上传大小限制、重试耗尽)永远不会再被收集,若计入会让媒体组
        轮询的 created_count == collected_count 永不成立,导致整个相册卡死发不出去,
        故与SENT一并排除,使相册能照常发出其余成功的成员。
        """
        if not message_ids:
            return 0

        count = 0
        for task in UploadTask.TASKS:
            if task.message_id in message_ids and task.status not in (UploadStatus.SENT, UploadStatus.FAILURE,
                                                                      UploadStatus.CANCELLED):
                count += 1

        return count

    def get_missing_parts(self) -> list:
        """获取缺失的分片索引。"""
        valid_parts = []
        for part in self.file_part:
            if isinstance(part, int) and 0 <= part < self.file_total_parts and part not in valid_parts:
                valid_parts.append(part)
            else:
                log.info(_('Filtered invalid part index: {part} (valid range: 0-{last_part}).').format(
                    part=part,
                    last_part=self.file_total_parts - 1
                ))

        if len(valid_parts) != len(self.file_part):
            self.file_part = valid_parts
            self.save_json()
            log.info(_('Cleaned part indices: {valid_parts}.').format(valid_parts=valid_parts))

        all_parts = set(range(self.file_total_parts))
        uploaded_parts = set(valid_parts)
        missing_parts = sorted(list(all_parts - uploaded_parts))

        log.info(_('Total parts: {all_parts}, uploaded: {uploaded_parts}, missing: {missing_parts}.').format(
            all_parts=all_parts,
            uploaded_parts=uploaded_parts,
            missing_parts=missing_parts
        ))
        return missing_parts
