# coding=UTF-8
# Author:Gentlesprite
# Software:PyCharm
# File:trmd_session.py
import asyncio

from pyrogram import raw
from pyrogram.raw.core import TLObject
from pyrogram.session import Session
from pyrogram.errors import (
    FloodWait,
    FloodPremiumWait,
    BadMsgNotification,
    InternalServerError,
    ServiceUnavailable
)

from trmd import log
from trmd.language import _
from trmd.enums import WaitingKind
from trmd.stdio import ConnectionStatus


class TRMDSession(Session):
    START_TIMEOUT = 10
    WAIT_TIMEOUT = 35
    SLEEP_THRESHOLD = 10
    MAX_RETRIES = 15
    RETRY_DELAY = 1

    async def invoke(
            self,
            query: TLObject,
            retries: int = MAX_RETRIES,
            timeout: float = WAIT_TIMEOUT,
            sleep_threshold: float = SLEEP_THRESHOLD,
            retry_delay: float = RETRY_DELAY
    ):
        async def _handle_reconnect(
                _waiting_kind: WaitingKind,
                _message: str,
                _retry_delay: float
        ) -> WaitingKind:
            """切换连接状态并等待底层重连完成后重试。"""
            if _waiting_kind != WaitingKind.RECONNECT:
                if _waiting_kind == WaitingKind.FLOOD:
                    ConnectionStatus.leave_flood()
                _waiting_kind = WaitingKind.RECONNECT
                ConnectionStatus.enter(_message)
            else:
                ConnectionStatus.update(_message)

            # 连接异常(含超时)多为连接已断或半开,若底层正在重建连接(is_started被清),先等待其重建完成再重试,
            # 避免在已断开或重建中的连接上反复发请求,既配合底层重连又避免加剧请求压力。
            if not self.is_started.is_set():
                try:
                    await asyncio.wait_for(self.is_started.wait(), self.WAIT_TIMEOUT)
                    log.info(
                        _('Connection restored, retrying call "{query_name}".').format(
                            query_name=query_name
                        )
                    )
                except asyncio.TimeoutError:
                    log.info(
                        _('Failed to call "{query_name}", waiting {retry_delay} seconds before resending.').format(
                            query_name=query_name,
                            retry_delay=_retry_delay
                        )
                    )
            await asyncio.sleep(_retry_delay)
            return _waiting_kind

        if isinstance(
                query, (raw.functions.InvokeWithoutUpdates, raw.functions.InvokeWithTakeout)
        ):
            inner_query = query.query
        else:
            inner_query = query

        query_name = '.'.join(inner_query.QUALNAME.split('.')[1:])
        waiting_kind = WaitingKind.NONE

        try:
            while True:
                # 请求失败时底层可能正在重连,每次重试前都等待连接就绪。
                show_waiting = not self.is_started.is_set()
                if show_waiting:
                    ConnectionStatus.enter_busy(_('Waiting for the client connection to be established.'))
                try:
                    await asyncio.wait_for(self.is_started.wait(), self.WAIT_TIMEOUT)
                except asyncio.TimeoutError:
                    pass
                finally:
                    if show_waiting:
                        ConnectionStatus.leave_busy()

                try:
                    ConnectionStatus.enter_busy(_('Sending "{query_name}" request.').format(query_name=query_name))
                    try:
                        result = await self.send(query, timeout=timeout)
                    except BaseException:
                        ConnectionStatus.leave_busy()
                        raise
                    ConnectionStatus.leave_busy()
                    ConnectionStatus.clear_failure()
                    if waiting_kind != WaitingKind.NONE:
                        if waiting_kind == WaitingKind.FLOOD:
                            ConnectionStatus.leave_flood()
                        else:
                            ConnectionStatus.leave()
                        waiting_kind = WaitingKind.NONE
                    return result
                except (FloodWait, FloodPremiumWait) as e:
                    amount = e.value

                    if amount > sleep_threshold >= 0:
                        raise
                    log.info(
                        _('[{client_name}] Waiting for {seconds} seconds before continuing (required by "{query_name}").').format(
                            client_name=self.client.name,
                            seconds=amount,
                            query_name=query_name
                        ))
                    message = _(
                        '[{client_name}] Too many requests, "{query_name}" requires waiting {seconds} seconds before continuing.').format(
                        client_name=self.client.name,
                        query_name=query_name,
                        seconds=amount
                    )
                    if waiting_kind != WaitingKind.FLOOD:
                        if waiting_kind == WaitingKind.RECONNECT:
                            ConnectionStatus.leave()
                        waiting_kind = WaitingKind.FLOOD
                        ConnectionStatus.enter_flood(message)
                    else:
                        ConnectionStatus.update_flood(message)

                    await asyncio.sleep(amount)
                except BadMsgNotification as e:
                    if e.code not in BadMsgNotification.RESENDABLE_CODES:
                        raise
                    log.info(
                        _('[{client_name}] Resending "{query_name}" due to: "{error}".').format(
                            client_name=self.client.name,
                            query_name=query_name,
                            error=e
                        ))
                    message = _(
                        '[{client_name}] Unable to call "{query_name}" due to "{error}", attempting to reconnect.').format(
                        client_name=self.client.name,
                        query_name=query_name,
                        error=e
                    )
                    waiting_kind = await _handle_reconnect(waiting_kind, message, retry_delay)
                except (OSError, InternalServerError, ServiceUnavailable) as e:
                    log.info(_('[{client_name}] Retrying "{query_name}" due to: "{error}".').format(
                        client_name=self.client.name,
                        query_name=query_name,
                        error=str(e) or repr(e)
                    ))
                    message = _(
                        '[{client_name}] Unable to call "{query_name}" due to "{error}", attempting to reconnect.').format(
                        client_name=self.client.name,
                        error=str(e) or repr(e),
                        query_name=query_name
                    )
                    waiting_kind = await _handle_reconnect(waiting_kind, message, retry_delay)
        finally:
            if waiting_kind == WaitingKind.FLOOD:
                ConnectionStatus.leave_flood()
            elif waiting_kind == WaitingKind.RECONNECT:
                ConnectionStatus.leave()
