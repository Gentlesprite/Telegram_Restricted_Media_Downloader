# coding=UTF-8
# Author:Gentlesprite
# Software:PyCharm
# File:send_media_group.py
import asyncio

from pyrogram import raw

from trmd import (
    log,
    console
)
from trmd.language import _
from trmd.types import UploadTask
from trmd.enums import UploadStatus


class SendMediaGroup:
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
                if self.downloader.is_paused:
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
