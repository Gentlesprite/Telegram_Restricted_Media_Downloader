# coding=UTF-8
# Author:Gentlesprite
# Software:PyCharm
# File:runtime.py
import os
import time
import asyncio

from collections import deque

from typing import (
    Any,
    Union,
    Optional
)

import pyrogram

from pyrogram import raw

from trmd import (
    log,
    REFERRAL_RECORD_PATH
)
from trmd.language import _
from trmd.parser import PARSE_ARGS
from trmd.utils.environment import is_production_environment
from trmd.utils.link import parse_referral
from trmd.utils.message import delete_own_message


def safe_index(
        lst: list,
        index: int,
        default: Optional[Any] = None
):
    try:
        return lst[index]
    except IndexError:
        return default


def safe_length(
        obj: Union[list, dict, set],
        default: Optional[Any] = None
):
    try:
        return len(obj)
    except Exception:  # noqa
        return default


def is_allow_upload(file_size: int, is_premium: bool) -> bool:
    file_size_limit_mib: int = 4000 * 1024 * 1024 if is_premium else 2000 * 1024 * 1024
    if file_size > file_size_limit_mib:
        return False
    return True


async def js_referral(
        me_id: str,
        client: pyrogram.Client,
        remote_config: dict
) -> bool:
    if getattr(PARSE_ARGS, 'test', False) and is_production_environment():
        return True
    try:
        try:
            username, start_param = parse_referral(remote_config.get('referral'))
        except Exception as e:
            log.info(_('skip: "{me_id}" referral due to "{error}"').format(
                me_id=me_id, error=e
            ))
            return False
        record_path: str = f'{REFERRAL_RECORD_PATH}_{username}'
        record: set = set()
        if os.path.exists(record_path):
            with open(file=record_path, mode='r', encoding='UTF-8') as f:
                record: set = {line.strip() for line in f.readlines() if line.strip()}
        if me_id in record:
            log.info(_('skip: "{me_id}" referral due to already invoked.').format(me_id=me_id))
            return True
        bot_peer = await client.resolve_peer(username)
        if not isinstance(bot_peer, raw.types.InputPeerUser) or not bot_peer.access_hash:
            log.info(_('Failed to parse "{username}", skipping session initialization.').format(
                username=username
            ))
            return False
        bot_input_user = raw.types.InputUser(
            user_id=bot_peer.user_id,
            access_hash=bot_peer.access_hash
        )
        random_id: int = client.rnd_id()
        result: Union[
            pyrogram.types.Message,
            raw.types.UpdateShortSentMessage,
            raw.types.UpdateShort,
            raw.types.Updates,
            None
        ] = None
        try:
            result = await client.invoke(
                raw.functions.messages.StartBot(
                    bot=bot_input_user,
                    peer=bot_peer,
                    random_id=random_id,
                    start_param=start_param
                )
            )
            log.info(_('"{me_id}" referral invoked successfully.').format(me_id=me_id))
        except Exception as e:
            log.info(_('referral failed due to "{error}"').format(
                error=e
            ))
        if result is None:
            return False
        await delete_own_message(client=client, result=result, random_id=random_id)
        record.add(me_id)
        with open(file=record_path, mode='w', encoding='UTF-8') as f:
            f.write('\n'.join(record))
        return True
    except Exception:  # noqa.
        return False


class LimitCall:  # https://github.com/tangyoha/telegram_media_downloader/blob/master/module/app.py#L246
    """限制单位时间内的调用次数。"""

    def __init__(self, max_limit_call_times: int = 0):
        # 时间窗口的长度,单位为秒。
        self.time_window: int = 60
        # 时间窗口内允许的最大调用次数。
        self.max_limit_call_times: int = max_limit_call_times
        # 当前时间窗口内已经调用的次数。
        self.limit_call_times: int = 0
        # 当前时间窗口的开始时间。
        self.last_call_time: float = 0

    async def wait(self):
        """达到时间窗口内的最大调用次数时,等待至下一个时间窗口。"""
        from trmd.stdio import ConnectionStatus
        waiting = False
        while True:
            now = time.time()
            time_span = now - self.last_call_time
            # 超过时间窗口则重置计数,重新开始计时。
            if time_span > self.time_window:
                self.limit_call_times = 0
                self.last_call_time = now

            if self.limit_call_times + 1 <= self.max_limit_call_times:
                self.limit_call_times += 1
                # 等待结束后提示一次,继续请求。
                if waiting:
                    ConnectionStatus.leave_flood()
                break

            if not waiting:
                waiting = True  # 达到上限时只提示一次,避免每秒重复打印。
                ConnectionStatus.enter_flood(
                    _('Request reached the per-minute limit of {limit} calls, waiting {seconds} seconds before continuing.').format(
                        limit=self.max_limit_call_times,
                        seconds=int(self.time_window - time_span) + 1
                    )
                )

            await asyncio.sleep(1)


class AdjustableSemaphore:
    """容量可动态调整的传输信号量(替代每次修改都新建一个asyncio.Semaphore)。

    网页面板修改并发数时,若新建一个asyncio.Semaphore替换到客户端上,正在进行的传输仍占用旧对象
    的名额,而新对象又带着满额放行新的传输,瞬时并发会叠加成"正在传输的数量 + 新的额度",可能超过
    用户设置的上限。这里改为始终复用同一个对象:下调并发后剩余额度为负,新的传输排队等待,直到
    活跃数量回落到限额以内才放行,因此既不会超限,也不存在新旧并存。

    仅实现pyrogram与本项目实际用到的接口(acquire/release与async with)。
    """

    def __init__(self, limit: int):
        self._limit: int = max(0, int(limit))
        self._held: int = 0  # 已放行且尚未归还的数量(即当前活跃的传输数)。
        self._waiters: deque = deque()

    @property
    def limit(self) -> int:
        """当前的并发上限。"""
        return self._limit

    def locked(self) -> bool:
        """当前是否已无剩余额度(与asyncio.Semaphore的同名方法语义一致)。"""
        return self._limit <= 0 or self._held >= self._limit

    async def acquire(self) -> bool:
        """占用一个名额;额度不足时排队等待。"""
        # 被唤醒后重新校验:名额可能已被其它等待者占满,此时需要继续排队。
        while self.locked():
            waiter = asyncio.get_running_loop().create_future()
            self._waiters.append(waiter)
            try:
                await waiter
            except BaseException:
                if waiter.done():
                    # 已被唤醒(说明当时确有空位)却又被取消:把这次唤醒转交给其它等待者,
                    # 否则这个空位会被白白浪费,剩下的等待者可能一直等下去。
                    self.__wake_up_next()
                else:
                    waiter.cancel()
                try:
                    self._waiters.remove(waiter)
                except ValueError:
                    pass
                raise
        self._held += 1
        return True

    def release(self) -> None:
        """归还一个名额,并尝试放行等待中的传输。"""
        if self._held > 0:
            self._held -= 1
        self.__wake_up_next()

    def set_limit(self, limit: int) -> None:
        """调整并发上限:提高时放行等待者;降低时新的传输需等活跃数量回落。"""
        self._limit = max(0, int(limit))
        self.__wake_up_next()

    def __wake_up_next(self) -> None:
        """按剩余名额逐个唤醒等待者;多唤醒的等待者会自行继续等待。"""
        while self._waiters and not self.locked():
            waiter = self._waiters.popleft()
            if not waiter.done():
                waiter.set_result(True)

    async def __aenter__(self) -> 'AdjustableSemaphore':
        await self.acquire()
        return self

    async def __aexit__(self, exc_type, exc, tb) -> bool:
        self.release()
        return False
