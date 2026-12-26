# coding=UTF-8
# Author:Gentlesprite
# Software:PyCharm
# File:resume_upload.py
import os
import hashlib
import inspect

from functools import partial

from typing import Union, Callable

from pyrogram import raw
from pyrogram.errors.exceptions import (
    PhotoSaveFileInvalid,
    PhotoInvalidDimensions
)

from trmd import (
    log,
    console
)
from trmd.language import _
from trmd.types import UploadTask
from trmd.path_tool import (
    get_mime_from_extension,
    split_path
)


class ResumeUpload:
    async def resume_upload(
            self,
            upload_task: UploadTask,
            progress: Callable = None,
            progress_args: tuple = ()
    ):
        missing_parts = upload_task.get_missing_parts()
        chat_id = upload_task.chat_id
        path = upload_task.file_path
        file_id = upload_task.file_id
        file_size: int = upload_task.file_size
        file_total_parts: int = upload_task.file_total_parts
        if not missing_parts:
            # 所有分片都已上传,准备发送消息。
            log.info(_('All parts uploaded, sending the message...'))
        else:
            log.info(_('Parts to upload: {missing}/{total}').format(missing=len(missing_parts), total=file_total_parts))
        # 上传缺失的分片。
        for part_index in missing_parts:
            try:
                # 全局暂停时挂起当前上传,恢复后从中断的分片继续。
                if self.downloader.is_paused:
                    await self.pause_event.wait()
                # 上传单个分片。
                part_size = 512 * 1024
                await self.client.save_file(
                    path=path,
                    file_id=file_id,
                    file_part=part_index
                )
                # 更新上传记录。
                upload_task.update_file_part(part_index)
                # 调用进度回调。
                if progress:
                    current_size = min((part_index + 1) * part_size, file_size)
                    func = partial(
                        progress,
                        current_size,
                        file_size,
                        *progress_args
                    )

                    if inspect.iscoroutinefunction(progress):
                        await func()
                    else:
                        await self.loop.run_in_executor(self.client.executor, func)

            except Exception as e:
                log.error(
                    _('[Upload missing part]:{part},[Status]:Failure,[Reason]:"{error}"').format(
                        part=part_index,
                        error=e
                    )
                )
                raise  # 重新抛出异常,由重试机制处理。

        # 检查是否所有分片都上传完成。
        if len(upload_task.file_part) != file_total_parts:
            raise Exception(_('Parts upload incomplete: {uploaded}/{total}').format(
                uploaded=len(upload_task.file_part),
                total=file_total_parts
            ))

        is_big = file_size > 10 * 1024 * 1024
        if is_big:
            file = raw.types.InputFileBig(
                id=file_id,
                parts=file_total_parts,
                name=os.path.basename(path)
            )
        else:
            md5_hash = hashlib.md5()
            with open(path, 'rb') as f:
                for chunk in iter(lambda: f.read(8192), b''):
                    md5_hash.update(chunk)
            md5_sum = ''.join([hex(i)[2:].zfill(2) for i in md5_hash.digest()])

            file = raw.types.InputFile(
                id=file_id,
                parts=file_total_parts,
                name=os.path.basename(path),
                md5_checksum=md5_sum
            )

        file_path: Union[str, None] = getattr(file, 'name', '')
        if not file_path:
            file_path = str(path) if isinstance(path, str) else ''

        mime_type = self.client.guess_mime_type(file_path) or get_mime_from_extension(file_path)
        file_name = split_path(file_path).get('file_name', 'file')

        if file_path.lower().endswith(('.jpg', '.jpeg', '.png', '.gif', '.webp')):
            try:
                media = raw.types.InputMediaUploadedPhoto(
                    file=file,
                    spoiler=False
                )
                media = await self.client.invoke(
                    raw.functions.messages.UploadMedia(
                        peer=await self.client.resolve_peer(chat_id),
                        media=media
                    )
                )
                media = raw.types.InputMediaPhoto(
                    id=raw.types.InputPhoto(
                        id=media.photo.id,
                        access_hash=media.photo.access_hash,
                        file_reference=media.photo.file_reference
                    ),
                    spoiler=False
                )
            except (PhotoInvalidDimensions, PhotoSaveFileInvalid) as e:
                obj: str = ''
                if isinstance(e, PhotoInvalidDimensions):
                    obj: str = _('dimension')
                elif isinstance(e, PhotoSaveFileInvalid):
                    obj: str = _('Size')
                p = _(
                    '[Photo]:"{file_path}" hit the Telegram {obj} limit, falling back to document upload due to "{error}"').format(
                    file_path=file_path,
                    obj=obj,
                    error=e
                )
                log.info(p)
                console.log(p, style='#FF4689')
                attributes = [raw.types.DocumentAttributeFilename(file_name=file_name)]
                media = await self.get_input_media_document(
                    chat_id=chat_id,
                    file=file,
                    attributes=attributes,
                    mime_type=mime_type
                )
        else:
            attributes = [raw.types.DocumentAttributeFilename(file_name=file_name)]
            if file_path.lower().endswith(('.mp4', '.mov', '.avi', '.mkv')):
                video_meta: Union[dict, None] = self.get_video_info(path)
                if video_meta:
                    attributes.append(raw.types.DocumentAttributeVideo(
                        supports_streaming=True,
                        duration=video_meta.get('duration'),
                        w=video_meta.get('width'),
                        h=video_meta.get('height')
                    ))
                    log.info(_('Video "{file_path}" will be uploaded in its original format.').format(
                        file_path=file_path
                    ))
                else:
                    p = _(
                        '[Video]:"{file_path}" failed to get video metadata, falling back to document upload.').format(
                        file_path=file_path
                    )
                    log.info(p)
                    console.log(p, style='#FF4689')
            media = await self.get_input_media_document(
                chat_id=chat_id,
                file=file,
                attributes=attributes,
                mime_type=mime_type
            )
        # 登记本文件的上传结果,供后续同文件任务(等待中的)复用其媒体引用直接发往各自频道。
        entry = UploadTask.UPLOADING_KEYS.get(upload_task.file_path)
        if entry is not None:
            entry['media'] = media
            entry['success'] = True
            entry['event'].set()
        self.upload_queue.put_nowait((media, upload_task))
