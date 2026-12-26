# coding=UTF-8
# Author:Gentlesprite
# Software:PyCharm
# File:send_media_worker.py
import asyncio

from pyrogram import (
    raw,
    utils
)

from trmd import (
    log,
    console
)
from trmd.language import _
from trmd.enums import UploadStatus


class SendMediaWorker:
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
                    log.info(_('[Upload Worker] Skipped cancelled upload task, file:"{file}".').format(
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
