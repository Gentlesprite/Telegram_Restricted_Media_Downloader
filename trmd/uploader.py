# coding=UTF-8
# Author:Gentlesprite
# Software:PyCharm
# Time:2025-09-06 23:00:00
# File:uploader.py
import os
import hashlib
import asyncio
import inspect

from functools import partial
from typing import (
    List,
    Dict,
    Union,
    Callable
)

import pyrogram

from pyrogram import (
    raw,
    utils
)
from pyrogram.errors.exceptions import (
    FilePartMissing,
    ChatAdminRequired,
    PhotoSaveFileInvalid,
    FilePartLengthInvalid,
    PhotoInvalidDimensions
)
from pyrogram.errors.exceptions.bad_request_400 import ChannelPrivate as ChannelPrivate_400
from pyrogram.errors.exceptions.not_acceptable_406 import ChannelPrivate as ChannelPrivate_406
from pymediainfo import MediaInfo

from trmd import (
    log,
    console
)
from trmd.language import _
from trmd.task import UploadTask
from trmd.enums import UploadStatus
from trmd.path_tool import get_mime_from_extension
from trmd.storage import (
    StorageType,
    TRMDStorage
)
from trmd.stdio import (
    MetaData,
    ProgressBar
)
from trmd.path_tool import (
    split_path,
    safe_delete
)
from trmd.utils import (
    ChatInfo,
    parse_link,
    is_allow_upload,
    get_chat_with_notify,
    truncate_display_filename
)


class TelegramUploader:
    def __init__(
            self,
            download_object
    ):
        self.downloader = download_object  # 下载器实例,网页记录经它统一落库。
        self.app = download_object.app
        self.client: pyrogram.Client = self.app.client
        self.loop: asyncio.AbstractEventLoop = download_object.loop
        self.event: asyncio.Event = asyncio.Event()
        self.pb: ProgressBar = download_object.pb
        self.is_premium: bool = self.client.me.is_premium
        self.current_task_num: int = 0
        self.is_bot_running = download_object.is_bot_running
        self.pause_event = download_object.pause_event  # 复用下载器的全局暂停事件,保证下载与上传状态一致。
        self.upload_queue: asyncio.Queue = asyncio.Queue()
        self.valid_link_cache = {}
        UploadTask.NOTIFY = download_object.done_notice
        UploadTask.DIRECTORY_NAME = os.path.join(UploadTask.DIRECTORY_NAME, str(download_object.my_id))
        asyncio.create_task(self.send_media_worker())

    @property
    def max_upload_retries(self) -> int:
        return self.app.user_config.max_upload_retries

    def notify_waiters(self) -> None:
        """通知排队等待上传名额的任务重新检查并发上限。

        上传任务用event.wait()阻塞等待名额,该事件只在一次上传结束(成功或失败)时被set;
        网页面板修改上传并发后调用本方法,让队列中已排队的任务立刻按新的上限重新判断,
        而不必等到下次上传结束或新命令进来才开始。
        """
        self.event.set()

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
                if self.app.is_paused:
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

    async def send_media_worker(self):
        # 在函数内部使用本地缓存。
        media_group_cache = {}  # media_group_id -> {message_id: media, ...}
        media_group_poll_tasks = {}  # media_group_id -> polling_task

        while self.is_bot_running:
            try:
                media, upload_task = await self.upload_queue.get()

                # 分片上传完成后、worker取出前可能被网页取消:跳过不入cache、不发送,
                # 否则已取消的成员仍会进media_group_cache,导致相册发出已取消的内容。
                if upload_task.status == UploadStatus.CANCELLED:
                    log.info(_('[Upload Worker] Skipped cancelled upload task, file="{file}".').format(
                        file=upload_task.file_name
                    ))
                    continue

                log.info(
                    _('[Upload Worker] Got upload task, chat_id={chat_id}, is_media_group={is_group}, message_id={message_id}').format(
                        chat_id=upload_task.chat_id,
                        is_group=upload_task.is_media_group,
                        message_id=upload_task.message_id
                    )
                )

                if upload_task.is_media_group and upload_task.send_as_media_group:
                    try:
                        media_group = await upload_task.get_media_group()
                        if not media_group:
                            log.info(_('[Upload Worker] Warning: media_group is empty.'))
                            continue

                        media_group_id = media_group[0].media_group_id
                        if not media_group_id:
                            log.info(_('[Upload Worker] Warning: media_group_id is empty.'))
                            # 如果不是媒体组，则作为单条消息发送。
                            await self.send_media(media, upload_task)
                            continue

                        chat_id = upload_task.chat_id
                        message_id = upload_task.message_id

                        if media_group_id not in media_group_cache:
                            # 使用字典来存储，键为message_id，值为InputSingleMedia。
                            media_group_cache[media_group_id] = {}

                        # 以message_id为键存储。
                        caption = upload_task.caption or ''
                        caption_entities = upload_task.caption_entities
                        entities = caption_entities or None
                        media_group_cache[media_group_id][message_id] = raw.types.InputSingleMedia(
                            media=media,
                            random_id=self.client.rnd_id(),
                            **await utils.parse_text_entities(
                                self.client,
                                text=caption,
                                parse_mode=None,
                                entities=entities
                            )
                        )
                        prompt = _(
                            '[Media group]:"{group_id}" collected {count} media, waiting for all uploads to finish.').format(
                            group_id=media_group_id,
                            count=len(media_group_cache[media_group_id])
                        )
                        console.log(
                            _('「📤Upload task」{prompt}').format(prompt=prompt))
                        upload_task.prompt = prompt

                        # 如果该媒体组还没有轮询任务，启动一个。
                        if media_group_id not in media_group_poll_tasks:
                            # 获取media_group中所有需要上传的message_id。
                            message_ids = {m.id for m in media_group}
                            poll_task = asyncio.create_task(
                                self.send_media_group(
                                    chat_id=chat_id,
                                    media_group=media_group,
                                    media_group_id=media_group_id,
                                    message_ids=message_ids,
                                    media_group_cache=media_group_cache,
                                    media_group_poll_tasks=media_group_poll_tasks)
                            )
                            media_group_poll_tasks[media_group_id] = poll_task
                            log.info(
                                _('[Upload Worker] Started polling task for media group "{group_id}", expected {total} files.').format(
                                    group_id=media_group_id,
                                    total=len(message_ids)
                                ))

                    except Exception as e:
                        log.info(
                            _('[Upload Worker] Error processing media group, falling back to single send due to "{error}"').format(
                                error=e
                            ))
                        # 出错时回退到单条发送。
                        await self.send_media(media, upload_task)

                else:
                    await self.send_media(media, upload_task)

            except Exception as e:
                log.error(_('[Upload Worker] Error due to "{error}"').format(
                    error=e
                ), exc_info=True)
            finally:
                self.upload_queue.task_done()

    async def send_media_group(
            self,
            chat_id: int,
            media_group: list,
            media_group_id: int,
            message_ids: set,
            media_group_cache: dict,
            media_group_poll_tasks: dict
    ):
        try:
            # 原始频道ID:下载占用键为(原始chat_id, message_id),用于精确判定本相册成员是否仍在下载中。
            origin_chat_id = getattr(getattr(media_group[0], 'chat', None), 'id', None) if media_group else None
            while self.is_bot_running:
                # 全局暂停时不判定媒体组是否就绪、也不发送:避免暂停期间部分成员尚未被调度下载/上传,
                # 被 has_pending_media_group_tasks 误判为"无待处理任务"而提前发出不完整的相册。恢复后继续按原逻辑判断。
                if self.app.is_paused:
                    await self.pause_event.wait()
                    continue
                await asyncio.sleep(1)  # 每1秒检查一次。

                # 成员入cache后才被网页取消时,created_count已排除它,但cache里仍留着其media。
                # 判定前同步剔除,避免collected_count偏大导致created==collected永不成立、整组相册卡死。
                cache = media_group_cache.get(media_group_id, {})
                for task in list(UploadTask.TASKS):
                    if task.message_id in message_ids and task.status == UploadStatus.CANCELLED:
                        cache.pop(task.message_id, None)

                # 检查两个条件：
                # 1. 所有需要上传的文件都已创建UploadTask（没有文件还在下载中）。
                # 2. 没有待处理的媒体组任务。
                created_count = UploadTask.get_media_group_task_count(message_ids)
                no_pending = not UploadTask.has_pending_media_group_tasks(
                    message_ids=message_ids, origin_chat_id=origin_chat_id)
                collected_count = len(media_group_cache.get(media_group_id, {}))

                log.debug(
                    _('[Upload Worker] Sending media group "{group_id}" created {created} tasks, pending: {pending}, collected media: {collected}.').format(
                        group_id=media_group_id,
                        created=created_count,
                        pending=not no_pending,
                        collected=collected_count
                    ))
                if created_count == collected_count and no_pending:
                    # 所有需要上传的文件都已创建且没有待处理任务，发送已收集的媒体。
                    if media_group_id in media_group_cache:
                        # 按照原始message_id的顺序排序。
                        sorted_media_group = []
                        for message in media_group:
                            msg_id = message.id
                            # 只发送在message_ids中的（用户选择的范围）。
                            if msg_id in message_ids and msg_id in media_group_cache[media_group_id]:
                                sorted_media_group.append(media_group_cache[media_group_id][msg_id])

                        if sorted_media_group:
                            log.info(
                                _('[Upload Worker] Sending media group "{group_id}", containing {count} media (expected {total} in total).').format(
                                    group_id=media_group_id,
                                    count=len(sorted_media_group),
                                    total=len(message_ids)
                                ))
                            try:
                                await self.client.invoke(
                                    raw.functions.messages.SendMultiMedia(
                                        peer=await self.client.resolve_peer(chat_id),
                                        multi_media=sorted_media_group
                                    ),
                                    sleep_threshold=60
                                )
                                prompt = _(
                                    '[Media group]:"{group_id}" upload completed, containing {count} media.').format(
                                    group_id=media_group_id,
                                    count=len(sorted_media_group)
                                )
                                console.log(_('「📤Upload task」{prompt}').format(prompt=prompt))
                                # 将已发送的媒体组任务状态更新为SENT。
                                for task in UploadTask.TASKS:
                                    if task.message_id in message_ids and task.status == UploadStatus.SUCCESS:
                                        task.status = UploadStatus.SENT
                                self.valid_link_cache = {k: v for k, v in self.valid_link_cache.items() if v != chat_id}
                            except Exception as send_error:
                                log.error(_('[Upload Worker] Failed to send media group due to "{error}"').format(
                                    error=send_error
                                ),
                                    exc_info=True)
                        else:
                            log.warning(_('[Upload Worker] Media group "{group_id}" has no media to send.').format(
                                group_id=media_group_id
                            ))

                    # 清理缓存和轮询任务。
                    if media_group_id in media_group_cache:
                        del media_group_cache[media_group_id]
                    if media_group_id in media_group_poll_tasks:
                        del media_group_poll_tasks[media_group_id]
                    break  # 轮询结束。
                else:
                    # 还有文件在下载中或还在上传，继续等待。
                    if created_count < len(message_ids):
                        log.debug(
                            _('[Upload Worker] Sending media group "{group_id}" created {created}/{total} tasks, waiting for download...').format(
                                group_id=media_group_id,
                                created=created_count,
                                total=len(message_ids)
                            ))
        except asyncio.CancelledError:
            log.info(_('[Upload Worker] Polling task for media group "{group_id}" was cancelled.').format(
                group_id=media_group_id
            ))
            if media_group_id in media_group_poll_tasks:
                del media_group_poll_tasks[media_group_id]
        except Exception as e:
            log.error(
                _('[Upload Worker] Polling task for media group "{group_id}" failed due to "{error}"').format(
                    group_id=media_group_id,
                    error=e
                ),
                exc_info=True
            )
            if media_group_id in media_group_cache:
                del media_group_cache[media_group_id]
            if media_group_id in media_group_poll_tasks:
                del media_group_poll_tasks[media_group_id]

    async def send_media(
            self,
            media: raw.types.InputMediaDocument,
            upload_task: UploadTask
    ):
        """发送单条媒体消息。"""
        try:
            chat_id = upload_task.chat_id
            caption = upload_task.caption or ''
            caption_entities = upload_task.caption_entities
            entities = caption_entities or None
            await self.client.invoke(
                raw.functions.messages.SendMedia(
                    peer=await self.client.resolve_peer(chat_id),
                    media=media,
                    random_id=self.client.rnd_id(),
                    **await utils.parse_text_entities(
                        self.client,
                        text=caption,
                        parse_mode=None,
                        entities=entities
                    )
                )
            )
            upload_task.status = UploadStatus.SENT
            self.valid_link_cache = {k: v for k, v in self.valid_link_cache.items() if v != chat_id}
            log.info(_('[Upload Worker] Single message sent, [Channel]: "{chat_id}"').format(
                chat_id=chat_id
            ))
        except Exception as e:
            log.error(_('[Upload Worker] Failed to send a single message due to "{error}"').format(
                error=e
            ), exc_info=True)

    @staticmethod
    def get_video_info(video_path: str) -> Union[Dict[str, int], None]:
        try:
            media_info = MediaInfo.parse(video_path)
            video_track = media_info.video_tracks[0]
            meta = {
                'width': video_track.width,
                'height': video_track.height,
                'duration': round(video_track.duration / 1000)
            }
            if all(meta.values()):
                return meta
        except Exception as e:
            log.error(_('Failed to get video metadata due to "{error}"').format(error=e))

    async def get_input_media_document(
            self,
            chat_id: Union[int, str],
            file: Union[raw.types.InputFile, raw.types.InputFileBig],
            attributes: List[raw.types.DocumentAttributeFilename],
            mime_type: str
    ) -> raw.types.InputMediaDocument:
        media = raw.types.InputMediaUploadedDocument(
            mime_type=mime_type,
            file=file,
            attributes=attributes,
            force_file=False,
            thumb=None
        )
        media = await self.client.invoke(
            raw.functions.messages.UploadMedia(
                peer=await self.client.resolve_peer(chat_id),
                media=media
            )
        )
        return raw.types.InputMediaDocument(
            id=raw.types.InputDocument(
                id=media.document.id,
                access_hash=media.document.access_hash,
                file_reference=media.document.file_reference
            )
        )

    async def create_upload_task(
            self,
            link: Union[str, int],
            upload_task: UploadTask
    ) -> None:
        if isinstance(link, str):
            if link.startswith('https://t.me/'):
                if link in self.valid_link_cache:
                    chat_id: Union[int, str] = self.valid_link_cache[link]
                else:
                    target_meta: Union[dict, None] = await parse_link(
                        client=self.client,
                        link=link
                    )
                    chat_id: Union[int, str] = target_meta.get('chat_id')
                    target_chat = await get_chat_with_notify(
                        user_client=self.client,
                        chat_id=chat_id
                    )
                    if not target_chat:
                        raise ValueError
                    # 缓存目标频道标题,让上传记录也能显示"标题(ID)"而非裸ID。
                    ChatInfo.add(chat=target_chat, chat_id=chat_id)
                    self.valid_link_cache[link] = chat_id
            else:
                chat_id: Union[int, str] = link
        else:
            chat_id: Union[int, str] = link
        file_path = upload_task.file_path
        file_size: int = os.path.getsize(file_path)
        upload_task.chat_id = chat_id
        if not is_allow_upload(file_size, self.is_premium):
            upload_task.error_msg = _(
                'Upload size exceeds the limit (2000MiB for regular users, 4000MiB for premium users)')
            upload_task.status = UploadStatus.FAILURE
            return None
        elif file_size == 0:
            upload_task.error_msg = _('Upload file size is 0')
            upload_task.status = UploadStatus.FAILURE
            return None

        retry = 0
        reset = 0
        # 锁定本次上传的重试上限,运行中修改配置不应让正在重试的任务按新上限被判死。
        max_retry = self.max_upload_retries
        while retry < max_retry:
            try:
                await self.__add_task(
                    upload_task=upload_task
                )
                return None
            except FilePartMissing as e:
                missing_part = getattr(e, 'value')
                console.log(
                    _('[Upload missing part]:{part},[Status]:Uploading.').format(part=missing_part))
                fp = upload_task.file_part
                if missing_part in fp:
                    fp.remove(missing_part)
                continue
            except FilePartLengthInvalid as e:
                # 复用了历史会话的分片缓存,但服务器端已不存在这些分片,最终上报分片长度无效,需要丢弃缓存并换用新的file_id重传全部分片。
                if reset >= max_retry:
                    upload_task.error_msg = str(e)
                    upload_task.status = UploadStatus.FAILURE
                    return None
                reset += 1
                upload_task.reset_upload(file_id=self.client.rnd_id())
                console.log(
                    _('「📤Upload task」[Resume]:"{file}",[Retry times]:{retry}/{max_retry},[Reason]:"{error}"').format(
                        file=file_path,
                        retry=reset,
                        max_retry=max_retry,
                        error=e
                    )
                )
                continue
            except (ChatAdminRequired, ChannelPrivate_400, ChannelPrivate_406) as e:
                upload_task.error_msg = str(e)
                upload_task.status = UploadStatus.FAILURE
                return None
            except Exception as e:
                console.log(
                    _('「📤Upload task」[Re-upload]:"{file}",[Retry times]:{retry}/{max_retry},[Reason]:"{error}"').format(
                        file=file_path,
                        retry=retry + 1,
                        max_retry=max_retry,
                        error=e
                    )
                )
                retry += 1  # 只有非FilePartMissing异常才递增重试计数。
                if retry == max_retry:
                    upload_task.error_msg = str(e)
                    upload_task.status = UploadStatus.FAILURE

    async def __add_task(
            self,
            upload_task: UploadTask
    ):
        file_path = upload_task.file_path
        # 同一本地文件已在上传中:
        # 等待主导任务完成,复用其已上传的媒体引用直接发往本任务频道,避免重复上传与源文件删除竞争。
        if file_path in UploadTask.UPLOADING_KEYS:
            entry = UploadTask.UPLOADING_KEYS[file_path]
            await entry['event'].wait()
            # 等待主导任务期间可能被网页取消:此时不能复用其媒体发出,也不能继续注册为新的主导任务。
            if upload_task.status == UploadStatus.CANCELLED:
                return
            if (
                    entry['success']
                    and entry['media'] is not None
                    and not (upload_task.is_media_group and upload_task.send_as_media_group)
            ):  # 媒体组任务禁止复用,避免把同组其它成员错配到本任务频道;单文件与/upload任务可复用。
                return await self.reuse_upload(upload_task, entry['media'])  # reuse_upload不写入上传记录,网页面板会少一条该任务的上传记录。
            UploadTask.UPLOADING_KEYS.pop(file_path, None)  # 主导任务失败,或本任务为媒体组(避免错组):本任务转为新的主导任务重新上传。
        # 成为该文件的主导上传任务,登记以便后续同文件任务复用。
        UploadTask.UPLOADING_KEYS[file_path] = {
            'event': asyncio.Event(),
            'media': None,
            'success': False
        }
        file_size = upload_task.file_size
        # 全局暂停时不占用上传名额,等待恢复后再继续;名额满时按原逻辑等待空位。
        while True:
            if upload_task.status == UploadStatus.CANCELLED:
                # 上面已登记UPLOADING_KEYS,提前退出必须配平,否则后续同文件任务永久等在这个event上。
                entry = UploadTask.UPLOADING_KEYS.get(file_path)
                if entry is not None:
                    entry['success'] = False
                    entry['event'].set()
                    UploadTask.UPLOADING_KEYS.pop(file_path, None)
                return
            if self.app.is_paused:
                await self.pause_event.wait()
                continue
            if self.current_task_num >= self.app.user_config.max_upload_task:  # v1.0.7 增加上传任务数限制。
                await self.event.wait()
                self.event.clear()
                continue
            break
        upload_task.status = UploadStatus.UPLOADING
        console.log(_('「📤Upload task」[Resume]:"{file}".').format(file=file_path)) if upload_task.file_part else None
        format_file_size: str = MetaData.suitable_units_display(file_size)
        upload_file_name: str = split_path(file_path).get('file_name') or ''
        task_id = self.pb.progress.add_task(
            description='📤',
            channel=str(upload_task.chat_id) if upload_task.chat_id else '',
            filename=truncate_display_filename(upload_file_name),
            fullname=upload_file_name,  # 完整文件名供网页面板展示,filename按终端宽度截断仅供终端显示。
            info=f'0.00B/{format_file_size}',
            total=file_size
        )
        upload_task.task_id = task_id  # 记录进度条任务ID,网页面板据此关联该上传任务的实时进度。
        _task = self.loop.create_task(
            self.resume_upload(
                upload_task=upload_task,
                progress=self.pb.upload,
                progress_args=(
                    self.pb.progress,
                    task_id,
                    upload_task
                )
            )
        )
        upload_task._task_handle = _task  # 复用实例属性保存句柄,网页取消时直接cancel。
        _task.add_done_callback(
            partial(
                self.upload_complete_callback,
                upload_task,
                task_id
            )
        )

        if _task:
            self.current_task_num += 1
            MetaData.print_current_task_num(
                prompt=_('[Current upload tasks]'),
                num=self.current_task_num
            )
            await _task

    async def reuse_upload(
            self,
            upload_task: UploadTask,
            media
    ):
        """复用主导任务已上传的媒体引用,直接发往本任务频道,避免重复上传与源文件删除竞争。"""
        upload_task.status = UploadStatus.UPLOADING
        try:
            await self.send_media(media, upload_task)
        except Exception as e:  # send_media 自身吞异常,此处仅为兜底。
            log.error(_('[Reuse upload] Failed to send due to "{error}"').format(
                error=e
            ), exc_info=True)
            upload_task.status = UploadStatus.FAILURE
            upload_task.error_msg = str(e)
            return None
        # send_media 内部只记录日志不抛异常,故以其是否把状态置为 SENT 判定成败。
        if upload_task.status != UploadStatus.SENT:
            upload_task.status = UploadStatus.FAILURE
            upload_task.error_msg = _('Failed to send by reusing uploaded media. See the log for details.')
            log.error(_('[Reuse upload] "{file_path}" failed to send.').format(file_path=upload_task.file_path))
            return None
        # 不做 UploadTask.TASKS.discard:与正常上传一致地保留在任务集中,供网页面板与统计表展示。
        return None

    def __storage_upload(
            self,
            upload_task: UploadTask,
            status: str,
            error_msg: str = ''
    ) -> None:
        """登记上传记录,经下载器统一落库,失败只记日志不影响主流程。"""

        file_name: str = upload_task.file_name or split_path(upload_task.file_path).get('file_name') or ''
        self.downloader.add_web_storage(
            TRMDStorage(
                storage_type=StorageType.UPLOAD,
                chat_id=upload_task.chat_id,
                chat_name=ChatInfo.get(upload_task.chat_id),
                message_id=upload_task.message_id,
                file_name=file_name,
                file_path=upload_task.file_path,
                file_size=upload_task.file_size,
                file_type=os.path.splitext(file_name)[1].lstrip('.'),
                status=status,
                error_msg=error_msg,
                link=''
            )
        )

    def upload_complete_callback(
            self,
            upload_task,
            task_id,
            _future
    ):
        try:
            __ = _future.result()
        except (asyncio.CancelledError, Exception) as e:
            self.current_task_num -= 1
            self.pb.progress.remove_task(task_id=task_id)
            self.event.set()
            # 主导任务失败:通知等待者并清理,使后续同文件任务可重新上传。
            entry = UploadTask.UPLOADING_KEYS.get(upload_task.file_path)
            if entry is not None:
                entry['success'] = False
                entry['event'].set()
            UploadTask.UPLOADING_KEYS.pop(upload_task.file_path, None)
            if isinstance(e, asyncio.CancelledError):
                # 网页取消时已由request_cancel置CANCELLED,此处不重复赋值、不登记记录。
                pass
            else:
                self.__storage_upload(
                    upload_task=upload_task,
                    status=UploadStatus.FAILURE,
                    error_msg=upload_task.error_msg or str(e) or _('Upload failed.')
                )
            log.info(e)
            return
        file_path: str = upload_task.file_path
        self.current_task_num -= 1
        self.pb.progress.remove_task(task_id=task_id)
        # 成功后保留 UPLOADING_KEYS 条目(含已上传媒体引用),供等待中的同文件任务复用;
        # 源文件删除仅由主导任务执行,复用任务不重复删除。
        if upload_task.file_size < 10 * 1024 * 1024:
            if not safe_delete(os.path.join(UploadTask.DIRECTORY_NAME, f'{upload_task.sha256}.json')):
                log.warning(_('Failed to delete the upload cache manager file for "{file_name}".').format(
                    file_name=os.path.basename(file_path)
                ))
            else:
                log.info(_('Successfully deleted the upload cache manager file for "{file_name}".').format(
                    file_name=os.path.basename(file_path)
                ))
        self.event.set()
        safe_delete(file_path) if upload_task.with_delete else None
        upload_task.status = UploadStatus.SUCCESS
        self.__storage_upload(upload_task=upload_task, status=UploadStatus.SUCCESS)
        MetaData.print_current_task_num(
            prompt=_('[Current upload tasks]'),
            num=self.current_task_num
        )

    def download_upload(self, with_upload: dict, file_path: str):
        if isinstance(with_upload, dict):
            asyncio.create_task(
                self.create_upload_task(
                    link=with_upload.get('link'),
                    upload_task=UploadTask(
                        chat_id=None,
                        file_path=file_path,
                        file_id=self.client.rnd_id(),
                        file_size=os.path.getsize(file_path),
                        file_part=[],
                        status=UploadStatus.PENDING,
                        with_delete=with_upload.get('with_delete'),
                        media_group=with_upload.get('media_group'),
                        message_id=with_upload.get('message_id'),
                        send_as_media_group=with_upload.get('send_as_media_group', False),
                        caption=with_upload.get('caption'),
                        caption_entities=with_upload.get('caption_entities'),
                        owner=with_upload.get('owner')
                    )
                )
            )
