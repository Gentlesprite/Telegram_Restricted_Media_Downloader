# coding=UTF-8
# Author:Gentlesprite
# Software:PyCharm
# File:resume_download.py
import os
import asyncio

from contextlib import aclosing
from typing import Callable, Union

import pyrogram

from pyrogram.errors import (
    FloodWait,
    FloodPremiumWait,
    AuthBytesInvalid,
    FileReferenceExpired
)
from trmd import (
    log,
    console
)
from trmd.language import _
from trmd.types import DownloadTask
from trmd.stdio import (
    MetaData,
    ConnectionStatus
)
from trmd.path_tool import (
    get_file_size,
    compare_file_size,
    safe_delete,
    safe_replace
)


class ResumeDownload:

    async def resume_download(
            self,
            message: pyrogram.types.Message,
            file_name: str,
            progress: Callable = None,
            progress_args: tuple = (),
            chunk_size: int = 1024 * 1024,
            compare_size: Union[int, None] = None,  # 不为None时,将通过大小比对判断是否为完整文件。
            download_type: str = None
    ) -> str:
        temp_path = f'{file_name}.temp'
        if os.path.exists(file_name) and compare_size:
            local_file_size: int = get_file_size(file_path=file_name)
            if compare_file_size(a_size=local_file_size, b_size=compare_size):
                console.log(
                    _('「📥Download task」[Resume]:"{file}",[Status]:[Already exists]').format(file=file_name))
                return file_name
            else:
                result: str = safe_replace(origin_file=file_name, overwrite_file=temp_path).get('e_code')
                log.warning(result) if result is not None else None
                log.warning(
                    _('Incomplete file, size: {file_size}/{compare_size}; renaming as cache: "{file_name}" -> "{temp_path}".').format(
                        file_size=get_file_size(file_name),
                        compare_size=compare_size,
                        file_name=file_name,
                        temp_path=temp_path
                    ))
        if os.path.exists(temp_path) and compare_size:
            local_file_size: int = get_file_size(file_path=temp_path)
            if compare_file_size(a_size=local_file_size, b_size=compare_size):
                console.log(
                    _('「📥Download task」[Resume]:"{file}",[Status]:[Already exists]').format(file=temp_path))
                result: str = safe_replace(origin_file=temp_path, overwrite_file=file_name).get('e_code')
                log.warning(result) if result is not None else None
                return file_name
            elif local_file_size > compare_size:
                safe_delete(temp_path)
                log.warning(
                    _('Invalid cache file "{temp_path}" removed ([Error size]: {local_file_size} > [Actual size]: {compare_size}).').format(
                        temp_path=temp_path,
                        local_file_size=local_file_size,
                        compare_size=compare_size
                    ))
        downloaded = os.path.getsize(temp_path) if os.path.exists(temp_path) else 0  # 获取已下载的字节数。
        cancelled: bool = False  # 网页发起取消时中止后续写入,保留已接收分块交由完成回调清理。
        if downloaded == 0:
            mode = 'wb'
        else:
            mode = 'r+b'
            console.log(
                _('「📥Download task」[Resume]:"{file}",[Error size]:{size}.').format(
                    file=file_name,
                    size=MetaData.suitable_units_display(downloaded)
                ))
        try:
            with open(file=temp_path, mode=mode) as f:
                skip_chunks: int = downloaded // chunk_size  # 计算要跳过的块数。
                aligned_size: int = skip_chunks * chunk_size  # 与服务端offset单位(1MiB)对齐,丢弃未对齐的尾部。
                if aligned_size != downloaded:
                    f.truncate(aligned_size)  # 截断错位的尾巴,避免续传后文件尺寸偏大。
                    log.warning(
                        _('Cache file "{temp_path}" is not block-aligned, "{downloaded}" -> "{aligned_size}", truncated.').format(
                            temp_path=temp_path,
                            downloaded=downloaded,
                            aligned_size=aligned_size
                        ))
                    downloaded = aligned_size
                f.seek(aligned_size)
                if skip_chunks == 0:  # 只有发生跳块续传时才记info,全新下载降为debug避免日志文件堆积无效记录。
                    log.debug(
                        _('Processing "{temp_path}" needs to skip blocks: "{downloaded}//{chunk_size}={skip_chunks}", file pointer moved to "{downloaded_pos}".').format(
                            temp_path=temp_path,
                            downloaded=downloaded,
                            chunk_size=chunk_size,
                            skip_chunks=skip_chunks,
                            downloaded_pos=downloaded
                        ))
                else:
                    log.info(
                        _('Processing "{temp_path}" needs to skip blocks: "{downloaded}//{chunk_size}={skip_chunks}", file pointer moved to "{downloaded_pos}".').format(
                            temp_path=temp_path,
                            downloaded=downloaded,
                            chunk_size=chunk_size,
                            skip_chunks=skip_chunks,
                            downloaded_pos=downloaded
                        ))
                while True:
                    try:
                        async with aclosing(self.client.stream_media(
                                message=message,
                                offset=skip_chunks,
                                download_type=download_type
                        )) as chunks:
                            async for chunk in chunks:
                                # 网页取消:立即停止写入,不把未完成的分块落盘为正式文件。
                                if DownloadTask.is_cancelled(message, getattr(message, 'id', None)):
                                    cancelled = True
                                    break
                                # 全局暂停时挂起当前传输,恢复后从中断处继续。
                                # 用超时轮询而非纯wait,使暂停期间发起的取消能在半个轮询周期内响应。
                                while self.is_paused:
                                    try:
                                        await asyncio.wait_for(self.pause_event.wait(), timeout=0.5)
                                    except asyncio.TimeoutError:
                                        pass
                                    if DownloadTask.is_cancelled(message, getattr(message, 'id', None)):
                                        cancelled = True
                                        break
                                if cancelled:
                                    break
                                f.write(chunk)
                                downloaded += len(chunk)
                                progress(downloaded, *progress_args)
                        if cancelled:
                            break
                        break
                    except AuthBytesInvalid as e:
                        log.warning(
                            _('The provided authorization bytes are invalid (possibly a temporary issue) due to "{error}"').format(
                                error=e
                            ))
                        break
                    except FileReferenceExpired as e:
                        try:
                            chat_id = message.chat.id
                            message_id = message.id
                            log.warning(
                                _('"{message_id}" file reference expired, re-fetching the message to refresh the reference due to "{error}"').format(
                                    message_id=message_id,
                                    error=e
                                ))
                            message = await self.client.get_messages(chat_id=chat_id, message_ids=message_id)
                            log.info(_('"{message_id}" file reference re-fetched.').format(message_id=message_id))
                            skip_chunks: int = downloaded // chunk_size
                            aligned_size: int = skip_chunks * chunk_size
                            if aligned_size != downloaded:
                                f.truncate(aligned_size)
                                log.warning(
                                    _('Cache file "{temp_path}" is not block-aligned, "{downloaded}" -> "{aligned_size}", truncated.').format(
                                        temp_path=temp_path,
                                        downloaded=downloaded,
                                        aligned_size=aligned_size
                                    ))
                                downloaded = aligned_size
                            f.seek(aligned_size)
                        except Exception as refresh_error:
                            log.error(_('Failed to re-fetch the file reference due to "{error}"').format(
                                error=refresh_error
                            ))
                            break
                    except (FloodWait, FloodPremiumWait) as e:
                        amount = e.value
                        ConnectionStatus.enter_flood(
                            _('[{client_name}] Too many download requests, wait {seconds} seconds before continuing.').format(
                                client_name=self.client.name,
                                seconds=amount
                            )
                        )
                        try:
                            await asyncio.sleep(amount)
                        finally:
                            ConnectionStatus.leave_flood()  # 取消打断sleep时也必须配对,否则限流计数泄漏、状态栏永久残留。
        except PermissionError as e:
            log.error(
                _('Unable to open temporary file "{temp_path}" in "{mode}" mode due to "{error}"').format(
                    mode=mode,
                    temp_path=temp_path,
                    error=e
                ))
            raise
        if cancelled:
            return file_name  # 缓存清理统一由完成回调负责。
        if compare_size is None or compare_file_size(a_size=downloaded, b_size=compare_size):
            __cache_temp_size: int = os.path.getsize(temp_path) if os.path.exists(temp_path) else 0
            result: str = safe_replace(origin_file=temp_path, overwrite_file=file_name).get('e_code')
            log.warning(result) if result is not None else None
            log.debug(
                _('Download complete, size: {local_size}/{remote_size}, renamed: "{temp_path}" -> "{file_name}".').format(
                    local_size=__cache_temp_size,
                    remote_size=compare_size,
                    temp_path=temp_path,
                    file_name=file_name
                ))
        return file_name
