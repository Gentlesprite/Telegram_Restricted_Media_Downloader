# coding=UTF-8
# Author:Gentlesprite
# Software:PyCharm
# File:get_file.py
import asyncio
import inspect
import functools

from hashlib import sha256
from collections import deque
from typing import Callable, AsyncGenerator

import pyrogram
from pyrogram import (
    raw,
    utils
)
from pyrogram.crypto import aes
from pyrogram.file_id import (
    FileId,
    FileType,
    ThumbnailSource
)
from pyrogram.errors import (
    FloodWait,
    FloodPremiumWait,
    AuthBytesInvalid,
    VolumeLocNotFound,
    CDNFileHashMismatch,
    FileReferenceExpired
)

from trmd import log, DOWNLOAD_TIMEOUT


class GetFile:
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
