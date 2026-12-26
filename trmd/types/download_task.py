# coding=UTF-8
# Author:Gentlesprite
# Software:PyCharm
# File:download_task.py
import time
import asyncio

from functools import wraps
from typing import (
    Union,
    Optional
)

import pyrogram

from trmd import (
    log,
    console
)
from trmd.language import _
from trmd.enums import (
    NoticeType,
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
            task.clear_file_name()  # 归零完成数,避免复用旧任务导致完成通知重复触发。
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
                else:
                    cls.DOWNLOADING_KEYS.discard(cls.download_key(message, key))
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
        """重置完成数,保留完成态成员,避免重发时进度回退。

        重新拉取(非重试)同一链接时调用,避免复用旧任务的 complete_num
        导致 done_notice 对同一链接重复触发完成通知;完成态成员不会被
        重新计数,故按成员状态重建,使完成数与展示状态保持一致。
        """
        self.file_name = {
            member.get('name') for member in self.member_info.values()
            if member.get('state') in (DownloadStatus.SUCCESS, DownloadStatus.SKIP) and member.get('name')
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
