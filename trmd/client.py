# coding=UTF-8
# Author:Gentlesprite
# Software:PyCharm
# Time:2025-02-25 01:26:00
# File:client.py
import math
import asyncio
import inspect
import functools

from hashlib import sha256
from datetime import datetime
from collections import deque
from contextlib import aclosing
from typing import (
    Union,
    Callable,
    Optional,
    AsyncIterator,
    AsyncGenerator
)

import pyrogram

from pyrogram import (
    raw,
    types,
    utils
)
from pyrogram.crypto import aes
from pyrogram.raw.core import TLObject
from pyrogram.session import (
    Auth,
    Session
)
from pyrogram.errors import (
    FloodWait,
    FloodPremiumWait,
    AuthBytesInvalid,
    VolumeLocNotFound,
    ServiceUnavailable,
    BadMsgNotification,
    CDNFileHashMismatch,
    InternalServerError,
    FileReferenceExpired
)
from pyrogram.file_id import (
    FileId,
    FileType,
    ThumbnailSource
)

from trmd import (
    log,
    DOWNLOAD_TIMEOUT
)
from trmd.utils import AdjustableSemaphore
from trmd.enums import (
    WaitingKind,
    DownloadType
)
from trmd.stdio import ConnectionStatus
from trmd.language import _


class TRMDClient(pyrogram.Client):

    def _rebuild_loop_bound_state(self) -> None:
        """2.2.27的start()会把两个传输信号量重建为普通asyncio.Semaphore,
        覆盖build_client()设置的AdjustableSemaphore,导致网页面板无法实时调整并发数。
        这里在重建后换回可调信号量,并保留本次重建前的额度(含运行时修改后的值)。
        """
        limits = (
            getattr(self.get_file_semaphore, 'limit', None),
            getattr(self.save_file_semaphore, 'limit', None),
        )
        super()._rebuild_loop_bound_state()
        for name, limit in zip(('get_file_semaphore', 'save_file_semaphore'), limits):
            rebuilt = getattr(self, name)
            value = limit if limit is not None else getattr(rebuilt, '_value', 1)
            setattr(self, name, AdjustableSemaphore(value))

    async def authorize(self) -> pyrogram.types.User:
        if self.bot_token:
            return await self.sign_in_bot(self.bot_token)

    @staticmethod
    async def authorize_web(login) -> pyrogram.types.User:
        """等待网页面板完成授权,再按标准流程初始化客户端并返回用户。"""
        await login.wait_ready()
        await login.client.start(use_qr=False)
        return login.client.me

    async def get_chat_history(
            self: pyrogram.Client,
            chat_id: Union[int, str],
            limit: int = 0,
            min_id: int = 0,
            max_id: int = 0,
            offset: int = 0,
            offset_id: int = 0,
            offset_date: datetime = utils.zero_datetime(),
            reverse: bool = False
    ) -> Optional[AsyncGenerator["types.Message", None]]:
        # https://github.com/tangyoha/telegram_media_downloader/blob/master/module/get_chat_history_v2.py
        current = 0
        total = limit or (1 << 31) - 1
        limit = min(100, total)

        while True:
            messages = await get_chunk(
                client=self,
                chat_id=chat_id,
                limit=limit,
                offset=offset,
                min_id=min_id,
                max_id=max_id + 1 if max_id else 0,
                from_message_id=offset_id,
                from_date=offset_date,
                reverse=reverse
            )

            if not messages:
                return

            offset_id = messages[-1].id + (1 if reverse else 0)

            for message in messages:
                yield message

                current += 1

                if current >= total:
                    return

    async def get_session(
            self,
            dc_id: Optional[int] = None,
            is_media: Optional[bool] = False,
            is_cdn: Optional[bool] = False,
            business_connection_id: Optional[str] = None,
            export_authorization: Optional[bool] = True,
            server_address: Optional[str] = None,
            port: Optional[int] = None,
            temporary: Optional[bool] = False
    ) -> "Session":
        if not dc_id:
            dc_id = await self.storage.dc_id()

        if business_connection_id:
            dc_id = self.business_connections.get(business_connection_id)

            if dc_id is None:
                connection = await self.session.invoke(
                    raw.functions.account.GetBotBusinessConnection(
                        connection_id=business_connection_id
                    )
                )

                dc_id = self.business_connections[business_connection_id] = connection.updates[0].connection.dc_id

        is_current_dc = await self.storage.dc_id() == dc_id

        if not temporary and is_current_dc and not is_media:
            # Only reachable on a connected client, where `session` is set.
            if self.session is None:
                raise ConnectionError(_('Client is not connected'))

            return self.session

        sessions = self.media_sessions if is_media else self.sessions

        if not temporary and sessions.get(dc_id):
            return sessions[dc_id]

        if not server_address or not port:
            dc_option = await self.get_dc_option(dc_id, is_media=is_media, ipv6=self.ipv6, is_cdn=is_cdn)

            server_address = server_address or dc_option.ip_address
            port = port or dc_option.port

        if is_media:
            auth_key = (await self.get_session(dc_id)).auth_key
        else:
            if not is_current_dc:
                auth_key = await Auth(
                    self,
                    dc_id,
                    server_address,
                    port,
                    await self.storage.test_mode()
                ).create()
            else:
                auth_key = await self.storage.auth_key()

        session = TRMDSession(
            self,
            dc_id,
            server_address,
            port,
            auth_key,
            await self.storage.test_mode(),
            is_media=is_media
        )

        if not temporary:
            sessions[dc_id] = session

        await session.start()

        if not is_current_dc and export_authorization:
            for __ in range(3):
                exported_auth = await self.invoke(
                    raw.functions.auth.ExportAuthorization(
                        dc_id=dc_id
                    )
                )

                try:
                    await session.invoke(
                        raw.functions.auth.ImportAuthorization(
                            id=exported_auth.id,
                            bytes=exported_auth.bytes
                        )
                    )
                except AuthBytesInvalid:
                    continue
                else:
                    break
            else:
                await session.stop()
                raise AuthBytesInvalid

        return session

    async def get_file(
            self,
            file_id: FileId,
            file_size: int = 0,
            limit: int = 0,
            offset: int = 0,
            progress: Callable | None = None,
            progress_args: tuple = ()
    ) -> AsyncGenerator[bytes, None]:
        async with self.get_file_semaphore:
            file_type = file_id.file_type

            if file_type == FileType.CHAT_PHOTO:
                if file_id.chat_id > 0:
                    peer = raw.types.InputPeerUser(
                        user_id=file_id.chat_id,
                        access_hash=file_id.chat_access_hash
                    )
                else:
                    if file_id.chat_access_hash == 0:
                        peer = raw.types.InputPeerChat(
                            chat_id=-file_id.chat_id
                        )
                    else:
                        peer = raw.types.InputPeerChannel(
                            channel_id=utils.get_channel_id(file_id.chat_id),
                            access_hash=file_id.chat_access_hash
                        )

                location = raw.types.InputPeerPhotoFileLocation(
                    peer=peer,
                    photo_id=file_id.media_id,
                    big=file_id.thumbnail_source == ThumbnailSource.CHAT_PHOTO_BIG
                )
            elif file_type == FileType.PHOTO:
                location = raw.types.InputPhotoFileLocation(
                    id=file_id.media_id,
                    access_hash=file_id.access_hash,
                    file_reference=file_id.file_reference,
                    thumb_size=file_id.thumbnail_size
                )
            else:
                location = raw.types.InputDocumentFileLocation(
                    id=file_id.media_id,
                    access_hash=file_id.access_hash,
                    file_reference=file_id.file_reference,
                    thumb_size=file_id.thumbnail_size
                )

            current = 0
            total = abs(limit) or (1 << 31) - 1
            chunk_size = 1024 * 1024
            offset_bytes = abs(offset) * chunk_size

            dc_id = file_id.dc_id

            try:
                session = await self.get_session(dc_id, is_media=True)

                async def fetch_part(part_offset: int):
                    return await session.invoke(
                        raw.functions.upload.GetFile(
                            location=location,
                            offset=part_offset,
                            limit=chunk_size
                        ),
                        timeout=DOWNLOAD_TIMEOUT,
                        sleep_threshold=30
                    )

                r = await fetch_part(offset_bytes)

                if isinstance(r, raw.types.upload.File):
                    # 最多保留八个请求,并按offset顺序交付结果。
                    prefetch_end = offset_bytes + total * chunk_size
                    if file_size:
                        prefetch_end = min(prefetch_end, file_size)
                    next_offset = offset_bytes + chunk_size
                    pending = deque()

                    try:
                        while True:
                            chunk = r.bytes
                            finished = len(chunk) < chunk_size or current + 1 >= total

                            if not finished:
                                while len(pending) < 8 and next_offset < prefetch_end:
                                    pending.append(asyncio.create_task(fetch_part(next_offset)))
                                    next_offset += chunk_size

                            yield chunk

                            current += 1
                            offset_bytes += chunk_size

                            if progress:
                                func = functools.partial(
                                    progress,
                                    min(offset_bytes, file_size)
                                    if file_size != 0
                                    else offset_bytes,
                                    file_size,
                                    *progress_args
                                )

                                if inspect.iscoroutinefunction(progress):
                                    await func()
                                else:
                                    loop = asyncio.get_running_loop()
                                    await loop.run_in_executor(self.executor, func)

                            if finished:
                                break

                            # 若报告的文件尺寸偏小,或最后一个完整块需额外请求确认结束,则继续按顺序探测。
                            r = (
                                await pending.popleft()
                                if pending
                                else await fetch_part(offset_bytes)
                            )
                    finally:
                        if pending:
                            for task in pending:
                                task.cancel()
                            await asyncio.gather(*pending, return_exceptions=True)

                elif isinstance(r, raw.types.upload.FileCdnRedirect):

                    cdn_session = await self.get_session(dc_id, is_cdn=True, temporary=True)

                    try:
                        while True:
                            r2 = await cdn_session.invoke(
                                raw.functions.upload.GetCdnFile(
                                    file_token=r.file_token,
                                    offset=offset_bytes,
                                    limit=chunk_size
                                ),
                                timeout=DOWNLOAD_TIMEOUT
                            )

                            if isinstance(r2, raw.types.upload.CdnFileReuploadNeeded):
                                try:
                                    await session.invoke(
                                        raw.functions.upload.ReuploadCdnFile(
                                            file_token=r.file_token,
                                            request_token=r2.request_token
                                        )
                                    )
                                except VolumeLocNotFound:
                                    break
                                else:
                                    continue

                            chunk = r2.bytes

                            # https://core.telegram.org/cdn#decrypting-files
                            decrypted_chunk = await asyncio.get_running_loop().run_in_executor(
                                self.executor,
                                aes.ctr256_decrypt,
                                chunk,
                                r.encryption_key,
                                bytearray(r.encryption_iv[:-4] + (offset_bytes // 16).to_bytes(4, "big"))
                            )

                            hashes = await session.invoke(
                                raw.functions.upload.GetCdnFileHashes(
                                    file_token=r.file_token,
                                    offset=offset_bytes
                                )
                            )

                            # https://core.telegram.org/cdn#verifying-files
                            def _check_all_hashes(
                                    hashes: list[raw.base.FileHash],
                                    decrypted_chunk: bytes
                            ) -> None:
                                for i, h in enumerate(hashes):
                                    cdn_chunk = decrypted_chunk[h.limit * i: h.limit * (i + 1)]
                                    CDNFileHashMismatch.check(
                                        h.hash == sha256(cdn_chunk).digest(),
                                        "h.hash == sha256(cdn_chunk).digest()"
                                    )

                            await asyncio.get_running_loop().run_in_executor(
                                self.executor,
                                _check_all_hashes,
                                hashes,
                                decrypted_chunk
                            )

                            yield decrypted_chunk

                            current += 1
                            offset_bytes += chunk_size

                            if progress:
                                func = functools.partial(
                                    progress,
                                    min(offset_bytes, file_size) if file_size != 0 else offset_bytes,
                                    file_size,
                                    *progress_args
                                )

                                if inspect.iscoroutinefunction(progress):
                                    await func()
                                else:
                                    loop = asyncio.get_running_loop()
                                    await loop.run_in_executor(self.executor, func)

                            if len(chunk) < chunk_size or current >= total:
                                break
                    except Exception as e:
                        raise e
                    finally:
                        await cdn_session.stop()
            except pyrogram.StopTransmission:
                raise
            except (FloodWait, FloodPremiumWait):
                raise
            except FileReferenceExpired:
                raise
            except AuthBytesInvalid:
                raise
            except Exception as e:
                log.exception(e)

    async def stream_media(
            self: "pyrogram.Client",
            message: Union["types.Message", str],
            limit: int = 0,
            offset: int = 0,
            download_type: str = None
    ) -> AsyncIterator[bytes]:

        if isinstance(message, types.Message) and message.live_photo is not None:
            # 实况照片消息同时含静态照片与动态视频,按实际下载类型选择下载内容。
            if download_type == DownloadType.LIVE_PHOTO:
                # 按实况照片下载时取视频部分,输出可播放的动态照片。
                file_id_obj = FileId.decode(message.live_photo.file_id)
                file_size: int = message.live_photo.file_size
            else:
                # 按普通照片下载时仅取静态照片部分。
                file_id_obj = FileId.decode(message.photo.file_id)
                file_size: int = message.photo.file_size
            if offset < 0:  # 负偏移表示从文件末尾倒数。
                if file_size == 0:
                    raise ValueError(_(
                        "Negative offset for live photo requires file_size"
                    ))

                chunks = math.ceil(file_size / 1024 / 1024)
                offset += chunks

            async with aclosing(self.get_file(file_id_obj, file_size, limit, offset)) as chunks:
                async for chunk in chunks:
                    yield chunk
            return

        available_media = (
            "audio", "document", "photo", "sticker",
            "animation", "video", "voice", "video_note", "new_chat_photo",
        )

        if isinstance(message, types.Message):
            for kind in available_media:
                media = getattr(message, kind, None)
                if media is not None:
                    break
            else:
                raise ValueError(_("This message doesn't contain any downloadable media"))
        else:
            media = message

        if isinstance(media, str):
            file_id_str = media
        else:
            file_id_str = media.file_id

        file_id_obj = FileId.decode(file_id_str)
        file_size = getattr(media, "file_size", 0)

        if offset < 0:
            if file_size == 0:
                raise ValueError(_(
                    "Negative offsets are not supported for file ids, pass a Message object instead"
                ))

            chunks = math.ceil(file_size / 1024 / 1024)
            offset += chunks

        async with aclosing(self.get_file(file_id_obj, file_size, limit, offset)) as chunks:
            async for chunk in chunks:
                yield chunk


async def get_chunk(
        *,
        client: pyrogram.Client,
        chat_id: Union[int, str],
        limit: int = 0,
        offset: int = 0,
        min_id: int = 0,
        max_id: int = 0,
        from_message_id: int = 0,
        from_date: datetime = utils.zero_datetime(),
        reverse: bool = False
):
    from_message_id = from_message_id or (1 if reverse else 0)
    messages = await utils.parse_messages(
        client,
        await client.invoke(
            raw.functions.messages.GetHistory(
                peer=await client.resolve_peer(chat_id),
                offset_id=from_message_id,
                offset_date=utils.datetime_to_timestamp(from_date),
                add_offset=offset * (-1 if reverse else 1) - (limit if reverse else 0),
                limit=limit,
                max_id=max_id,
                min_id=min_id,
                hash=0
            ),
            sleep_threshold=60
        ),
        replies=0
    )

    if reverse:
        messages.reverse()

    return messages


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
                        _('[{client_name}] Resending "{query_name}" due to "{error}".').format(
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
                    log.info(_('[{client_name}] Retrying "{query_name}" due to "{error}".').format(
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
