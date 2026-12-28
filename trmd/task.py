# coding=UTF-8
# Author:Gentlesprite
# Software:PyCharm
# Time:2025-02-27 17:38:00
# File:task.py
import os
import json
import math
import time
import asyncio

from functools import wraps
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
    UploadStatus,
    DownloadStatus
)


class DownloadTask:
    """下载任务,按链接维护待下载的消息与其下载进度统计。"""

    TASKS: dict = {}  # 链接 -> DownloadTask。
    ORDER: list = []  # 链接首次出现的顺序,调度器按此顺序派发。
    DOWNLOADING_KEYS: set = set()  # (chat_id, message_id) -> 正在下载中的消息,防止不同链接(如媒体组与组内单条?single)并发下载同一消息导致数据竞争。
    PENDING_ENQUEUE: set = set()  # 已发起解析但尚未入队的链接,解析期间该消息在任务体系中不存在任何对象,供上传侧媒体组轮询判定"是否还有成员未入队"。
    CANCELLED_KEYS: set = set()  # (chat_id, message_id) -> 网页发起取消的下载消息,resume_download每收到一块即检查并中止,完成回调据此跳过成功判定与重试。

    def __init__(self, link: Union[str, int]):
        self.link: str = str(link)
        self.link_type: Optional[str] = None
        self.chat_id: Union[str, int, None] = None
        self.member_num: int = 0
        self.complete_num: int = 0
        self.file_name: set = set()
        self.error_msg: dict = {}
        self.fail_id: set = set()  # 已彻底失败(重试耗尽)的消息ID。
        self.cancel_id: set = set()  # 已由网页取消的消息ID,与fail_id一样退出进度基数但不计入成功或失败统计。
        self.items: dict = {}  # 消息ID -> 待下载消息(dict,字段见add_item)。
        self.member_info: dict = {}  # 消息ID -> 该链接下消息的展示信息与状态,完成后不移除。
        self.max_retry: int = 0  # 该任务锁定的下载重试上限(首次创建时写入,重试沿用);0表示尚未锁定。
        self.owner: Union[int, None] = None  # 创建该任务的用户ID,用于「谁创建就通知谁」。

    @property
    def fail_num(self) -> int:
        """彻底失败(重试耗尽)的文件数。"""
        return len(self.fail_id)

    @property
    def cancel_num(self) -> int:
        """已取消的文件数。"""
        return len(self.cancel_id)

    @classmethod
    def get_or_create(cls, link: Union[str, int]) -> 'DownloadTask':
        """获取链接对应的下载任务,不存在时创建并记录顺序。"""
        _link: str = str(link)
        task: Union[DownloadTask, None] = cls.TASKS.get(_link)
        if task is None:
            task = cls(_link)
            cls.TASKS[_link] = task
            cls.ORDER.append(_link)
        return task

    @classmethod
    def get(cls, link: Union[str, int, None]) -> Union['DownloadTask', None]:
        """获取链接对应的下载任务。"""
        return cls.TASKS.get(str(link))

    @classmethod
    def ordered_tasks(cls) -> list:
        """按链接首次出现的顺序返回下载任务。"""
        return [cls.TASKS[link] for link in list(cls.ORDER) if link in cls.TASKS]

    @classmethod
    def add_item(
            cls,
            link: Union[str, int],
            chat_id: Union[str, int],
            message: Union[pyrogram.types.Message, list],
            link_type: Optional[str] = None,
            retry: Optional[dict] = None,
            with_upload: Optional[dict] = None,
            diy_download_type: Optional[list] = None
    ) -> None:
        """将消息加入下载任务,已存在时重置为排队状态。"""
        task: DownloadTask = cls.get_or_create(link)
        messages: list = message if isinstance(message, list) else [message]
        retry_dict: dict = retry if retry else {'id': -1, 'count': 0}
        retry_id: int = int(retry_dict.get('id') or -1)
        retry_count: int = int(retry_dict.get('count') or 0)
        if retry_count == 0:
            task.clear_error()  # 非重试(重新拉取)的任务,清空该链接此前的失败记录。
            task.clear_fail()
        for _message in messages:
            key: int = int(getattr(_message, 'id', 0))
            if retry_count != 0 and key != retry_id:
                continue  # 重试时只保留需要重试的那条消息,避免整个媒体组被重复排队。
            task.remove_fail(message_id=key)  # 重新排队(含重试)时,清除该消息的失败记录。
            task.cancel_id.discard(key)  # 重新排队时清除此前的取消标记,避免进度基数被多扣。
            existing: Union[dict, None] = task.items.get(key)
            current_status: Optional[str] = existing.get('status') if existing else None
            # 正在下载中的消息不降级为排队:避免面板把"下载中"误显示为"队列中",也避免被调度器重复拉起。
            # 例外: 若该消息已无活动下载协程占用(DOWNLOADING_KEYS不含其键, 说明此前崩溃/被强杀后未回写终态)。
            # 则视为孤儿并恢复为排队,避免重拉链接时永久卡在DOWNLOADING。
            dl_key = cls.download_key(_message, key)
            orphan_downloading: bool = (
                    current_status == DownloadStatus.DOWNLOADING
                    and dl_key is not None
                    and dl_key not in cls.DOWNLOADING_KEYS
            )
            if orphan_downloading:
                cls.DOWNLOADING_KEYS.discard(dl_key)  # 防御性清理可能残留的占用标记。
            re_enqueue: bool = current_status != DownloadStatus.DOWNLOADING or orphan_downloading
            task.update_member(  # 登记链接成员,包括下载完成后仍需展示的消息。
                message_id=key,
                status=DownloadStatus.PENDING if re_enqueue else None,
                date=str(getattr(_message, 'date', '') or '')
            )
            item: Union[dict, None] = task.items.get(key)
            if item is None:
                task.items[key] = {
                    'link': task.link,
                    'chat_id': chat_id,
                    'message': _message,
                    'link_type': link_type,
                    'retry': retry_dict,
                    'with_upload': with_upload,
                    'diy_download_type': diy_download_type,
                    'status': DownloadStatus.PENDING,
                    'create_time': time.time(),
                    'meta': None  # 网页面板的展示信息缓存。
                }
            elif re_enqueue:
                item['status'] = DownloadStatus.PENDING  # 重试时重置状态。
            # 正在下载中(re_enqueue 为 False)时保留原状态,不做降级。
            if re_enqueue and key in task.member_info:
                # item重排时同步member_info状态与提示,避免成员仍显示旧的SKIP/SUCCESS状态或旧的不支持原因note。
                task.member_info[key]['state'] = DownloadStatus.PENDING
                task.member_info[key]['note'] = ''
        task.clear_file_name()  # 按最新成员状态重建file_name与complete_num,重排为PENDING的成员不计入完成数。

    def set_item_status(self, message_id: Union[int, str], status: str) -> None:
        """设置指定消息的排队状态,并同步到链接成员。"""
        item: Union[dict, None] = self.items.get(int(message_id))
        if item is not None:
            item['status'] = status
        self.update_member(message_id=message_id, status=status)

    def update_member(
            self,
            message_id: Union[int, str],
            status: Optional[str] = None,
            name: Optional[str] = None,
            size: Optional[str] = None,
            size_byte: Optional[int] = None,
            date: Optional[str] = None,
            task_id: Optional[int] = None,
            note: Optional[str] = None
    ) -> None:
        """登记或更新链接下某个消息成员的展示信息与状态。"""
        key: int = int(message_id)
        member: dict = self.member_info.get(key) or {
            'name': _('Message {key}').format(key=key),
            'size': '',
            'size_byte': 0,
            'date': '',
            'state': DownloadStatus.PENDING,
            'task_id': None,
            'note': ''
        }
        if status and not (
                member.get('state') in (DownloadStatus.SUCCESS, DownloadStatus.SKIP)
                and status in (DownloadStatus.PENDING, DownloadStatus.SKIP, DownloadStatus.CANCELLED)
        ):
            member['state'] = status
        if name:
            member['name'] = name
        if size:
            member['size'] = size
        if size_byte is not None:
            member['size_byte'] = int(size_byte)
        if date is not None:
            member['date'] = date
        if task_id is not None:
            member['task_id'] = task_id
        if note:
            member['note'] = note
        self.member_info[key] = member

    def remove_item(self, message_id: Union[int, str]) -> None:
        """从下载任务中移除指定的消息。"""
        self.items.pop(int(message_id), None)

    def get_pending_items(self, limit: int = 50) -> dict:
        """获取该下载任务中排队(PENDING)的消息。"""
        items: list = [item for item in self.items.values() if item.get('status') == DownloadStatus.PENDING]
        return {'items': items[:limit], 'total': len(items)}

    @classmethod
    def queued_items(cls, limit: int = 50) -> list:
        """获取尚未开始下载(PENDING)的消息。"""
        result: list = []
        for task in cls.ordered_tasks():
            for item in task.items.values():
                if item.get('status') == DownloadStatus.PENDING:
                    result.append(item)
        return result[:limit]

    @classmethod
    def download_key(cls, message: Union['pyrogram.types.Message', None], message_id: Union[int, str, None] = None) -> \
            Union[tuple, None]:
        """构造下载占用键(chat_id, message_id),message.chat为空时返回None。

        用于DOWNLOADING_KEYS的并发去重。部分消息(如由序列化进度重建的消息)的
        message.chat可能为None,此时无法形成有效去重键,返回None交由调用方跳过去重判定。
        """
        if not isinstance(message, pyrogram.types.Message):
            return None
        chat = getattr(message, 'chat', None)
        inner_message_id = getattr(message, 'id', None)
        if chat is None:
            # 这类消息下载后通常落在UNKNOWN_CHAT_ID目录,可据此反查根因。
            log.warning(
                _('The chat of message "{inner_message_id}" is empty (possibly deleted or inaccessible), cannot build the dedup key, skipped concurrent dedup.').format(
                    inner_message_id=inner_message_id
                ))
            return None
        return chat.id, message_id if message_id is not None else inner_message_id

    @classmethod
    def pick_pending(cls) -> Union[dict, None]:
        """按链接首次出现的顺序取出一个排队(PENDING)中的消息。

        若消息已被其他任务占用(正在下载中),则跳过,避免相同消息被多个链接并发下载导致数据竞争。
        """
        for task in cls.ordered_tasks():
            for item in task.items.values():
                if item.get('status') != DownloadStatus.PENDING:
                    continue
                message = item.get('message')
                if not isinstance(message, pyrogram.types.Message):
                    continue
                if cls.download_key(message) in cls.DOWNLOADING_KEYS:
                    continue
                return item
        return None

    @classmethod
    def has_task(cls) -> bool:
        """判断是否还存在未处理完毕或未开始的任务。"""
        for task in cls.ordered_tasks():
            for item in task.items.values():
                if item.get('status') in (DownloadStatus.PENDING, DownloadStatus.DOWNLOADING):
                    return True
        return False

    @classmethod
    def has_pending_message(cls, message_ids: set, chat_id: Optional[int] = None) -> bool:
        """判断指定消息中是否仍有处于排队或下载中的项(按消息范围判定,不做全局检查)。

        Args:
            message_ids: 需要检查的message_id集合(如媒体组全部成员)。
            chat_id: 原始频道ID。给出时按下载占用键(chat_id, message_id)精确匹配,用于捕捉"同一条消息正被其它链接并发下载中"的情况。

        Returns:
            存在排队/下载中的成员返回True,否则False。
        """
        if chat_id is not None:
            for message_id in message_ids:
                if (chat_id, message_id) in cls.DOWNLOADING_KEYS:
                    return True
        for task in cls.ordered_tasks():
            for key, item in task.items.items():
                if key not in message_ids:
                    continue
                if chat_id is not None:
                    message = item.get('message')
                    if not isinstance(message, pyrogram.types.Message):
                        continue
                    if getattr(message, 'chat', None) is not None and message.chat.id != chat_id:
                        continue
                if item.get('status') in (DownloadStatus.PENDING, DownloadStatus.DOWNLOADING):
                    return True
        return False

    @classmethod
    def has_pending_enqueue(cls) -> bool:
        """判断是否还有已发起解析、尚未入队(items)的链接。

        范围下载(如/forward受限回退)会把整段拆成逐条链接串行解析,解析完成前该消息
        既不在DOWNLOADING_KEYS也不在items中,上传侧媒体组轮询会把它误判为"不存在"
        而提前发出不完整的相册,迟到的成员再被单独发送,故解析期间在此登记。
        """
        return bool(cls.PENDING_ENQUEUE)

    @classmethod
    def is_cancelled(cls, message: Union['pyrogram.types.Message', None],
                     message_id: Union[int, str, None] = None) -> bool:
        """判断消息是否已被网页取消,用于传输循环逐块检查。"""
        key: Union[tuple, None] = cls.download_key(message, message_id)
        if key is None:
            message_id = int(message_id) if isinstance(message_id, (int, str)) else getattr(message, 'id', None)
            return message_id is not None and ('single', message_id) in cls.CANCELLED_KEYS
        return key in cls.CANCELLED_KEYS

    @classmethod
    def request_cancel(
            cls,
            link: Union[str, int, None] = None,
            message_id: Union[int, str, None] = None,
            chat_id: Union[int, str, None] = None
    ) -> int:
        """请求取消下载,返回实际标记的待取消消息数。

        link与message_id均给出时取消单条消息,只给出link时取消该链接,均不给出时取消全部。
        排队中的消息直接置为CANCELLED,下载中的消息登记到CANCELLED_KEYS由传输循环中止。
        """
        cancelled: int = 0
        for task in list(cls.TASKS.values()):
            if link is not None and task.link != str(link):
                continue
            if chat_id is not None and str(task.chat_id) != str(chat_id):
                continue
            for key, item in list(task.items.items()):
                if message_id is not None and key != int(message_id):
                    continue
                if item.get('status') not in (DownloadStatus.PENDING, DownloadStatus.DOWNLOADING):
                    continue
                if (
                        item.get('status') == DownloadStatus.PENDING
                        and task.member_info.get(key, {}).get('state') in (DownloadStatus.SUCCESS, DownloadStatus.SKIP)
                ):
                    task.remove_item(key)
                    continue  # 完成态成员只移出队列,不写取消、不回退完成状态。
                message = item.get('message')
                if item.get('status') == DownloadStatus.DOWNLOADING:
                    dl_key: Union[tuple, None] = cls.download_key(message, key)
                    cls.CANCELLED_KEYS.add(dl_key if dl_key is not None else ('single', key))
                    # 复用item里登记的协程句柄,直接cancel打断任意层级的等待(含会话层FloodWait)。
                    running: Union[object, None] = item.get('task')
                    if running is not None:
                        running.cancel()
                # PENDING成员未持有全局DOWNLOADING_KEYS占用标记,不在此discard以免误删其他链接正在下载同一消息的锁。
                task.set_item_status(message_id=key, status=DownloadStatus.CANCELLED)
                task.cancel_id.add(key)
                cancelled += 1
        return cancelled

    @classmethod
    def clear_cancel_keys(cls, message: Union['pyrogram.types.Message', None],
                          message_id: Union[int, str, None] = None) -> None:
        """下载结束(成功或取消)后清除该消息的取消登记,避免残留标记影响后续重试。"""
        key: Union[tuple, None] = cls.download_key(message, message_id)
        if key is not None:
            cls.CANCELLED_KEYS.discard(key)
        inner_id: Union[int, None] = int(message_id) if isinstance(message_id, (int, str)) else getattr(message, 'id',
                                                                                                        None)
        if inner_id is not None:
            cls.CANCELLED_KEYS.discard(('single', inner_id))

    def add_file_name(self, file_name: str) -> None:
        """记录已完成的文件名,并同步完成数。"""
        self.file_name.add(file_name)
        self.complete_num = len(self.file_name)

    def set_error(self, value, key: Optional[str] = None) -> None:
        """记录下载错误信息。"""
        self.error_msg[key if key else 'all_member'] = value

    def clear_error(self, key: Optional[str] = None) -> None:
        """清除下载错误信息,指定key时只清除该文件的失败记录。"""
        if key is None:
            self.error_msg.clear()
            return
        self.error_msg.pop(key, None)

    def add_fail(self, message_id: Union[int, str]) -> None:
        """记录彻底失败(重试耗尽)的消息,并回退其完成计数。"""
        key: int = int(message_id)
        self.fail_id.add(key)
        member: Union[dict, None] = self.member_info.get(key)
        if member:
            self.file_name.discard(member.get('name'))
            self.complete_num = len(self.file_name)

    def remove_fail(self, message_id: Union[int, str]) -> None:
        """移除消息的失败记录,该消息重新排队或下载成功时调用。"""
        self.fail_id.discard(int(message_id))

    def clear_fail(self) -> None:
        """清空全部失败记录。"""
        self.fail_id.clear()

    def clear_file_name(self) -> None:
        """按当前完成态成员重建file_name与complete_num:含SUCCESS及文件已存在的SKIP(无note),排除已重排成员与不支持类型SKIP(有note)。"""
        self.file_name = {
            member.get('name') for member in self.member_info.values()
            if (member.get('state') == DownloadStatus.SUCCESS or (
                    member.get('state') == DownloadStatus.SKIP and not member.get('note')
            )) and member.get('name')
        }
        self.complete_num = len(self.file_name)

    def on_create_task(func):  # noqa.
        @wraps(func)  # noqa.
        async def wrapper(self, *args, **kwargs):
            message_ids = kwargs.get('message_ids')
            retry_info = kwargs.get('retry') or {}
            link = message_ids
            if isinstance(message_ids, pyrogram.types.Message):
                link = retry_info.get('link') or (message_ids.link if message_ids.link else message_ids.id)
            task: DownloadTask = DownloadTask.get_or_create(link)
            res: dict = await func(self, *args, **kwargs)  # noqa.
            status: Union[str, None] = res.get('status')
            e_code: Union[dict, None] = res.get('e_code')
            if status == DownloadStatus.FAILURE:
                task.error_msg = e_code
                # 链接级解析失败(如频道不存在/消息不存在)不会走 add_item,导致网页没有失败成员、无法归类到失败板块。
                # 登记一个 message_id=-1 的哨兵失败成员(真实消息 id 从 1 起,-1 无歧义),让现有网页逻辑自然识别为失败。
                fail_reason: str = (e_code or {}).get('error_msg') or (e_code or {}).get('all_member') or _(
                    'Download failed')
                task.update_member(message_id=-1, status=DownloadStatus.FAILURE, name=fail_reason)
                task.add_fail(-1)
                reason: str = e_code.get('error_msg')
                if reason:
                    log.error(
                        _('「📥Download task」[Link]:"{link}"{error},[Reason]:"{detail}",[Status]:Failure.').format(
                            link=link,
                            error=reason,
                            detail=e_code.get("all_member")
                        ))
                else:
                    log.warning(
                        _('「📥Download task」[Link]:"{link}"{detail},[Status]:Failure.').format(
                            link=link,
                            detail=e_code.get("all_member")
                        ))
            elif status == DownloadStatus.DOWNLOADING:
                # 若同一链接此前曾解析失败(登记过 -1 哨兵成员/失败计数/错误),本次成功需清除,避免残留失败计数。
                task.member_info.pop(-1, None)
                task.fail_id.discard(-1)
                task.error_msg = {}
            return res

        return wrapper

    def on_complete(func):  # noqa.
        @wraps(func)  # noqa.
        def wrapper(self, *args, **kwargs):
            res = func(self, *args, **kwargs)  # noqa.
            if all(i is None for i in res):
                return None
            link, file_name = res
            task: Union[DownloadTask, None] = DownloadTask.get(link)
            if task is None:
                return res
            task.add_file_name(file_name)
            if task.member_num == task.complete_num:
                console.log(
                    _('「📥Download task」[Link]:"{link}",[Status]:Success.').format(link=link))
                task.error_msg = {}
                asyncio.create_task(
                    self.done_notice(
                        _('"{link}" download completed.').format(link=link),
                        requester=task.owner,
                        notice_type=NoticeType.DOWNLOAD
                    )
                )
                log.info(_('Link "{link}" download completed.').format(link=link))
            return res

        return wrapper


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
