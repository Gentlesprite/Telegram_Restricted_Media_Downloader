# coding=UTF-8
# Author:Gentlesprite
# Software:PyCharm
# File:download_scheduler.py
import asyncio

from typing import Union

import pyrogram

from trmd import log
from trmd.language import _
from trmd.types import DownloadTask
from trmd.enums import DownloadStatus


class DownloadScheduler:
    async def download_scheduler(self) -> None:
        """下载调度器,按最大并发数依次把排队中的消息派发为下载任务。"""
        while True:
            item: Union[dict, None] = None
            dispatched: bool = False
            # 全局暂停时不派发新下载任务,等待恢复后再继续。
            if self.is_paused:
                await self.pause_event.wait()
                continue
            try:
                while self.current_task_num < self.user_config.max_download_task:
                    item = DownloadTask.pick_pending()
                    if item is None:
                        break
                    task: DownloadTask = DownloadTask.get(item.get('link'))
                    message: pyrogram.types.Message = item.get('message')
                    # 标记该消息正在下载,防止其他任务(如媒体组与组内?single)并发下载同一消息导致数据竞争。
                    dl_key = DownloadTask.download_key(message)
                    if dl_key is not None:
                        DownloadTask.DOWNLOADING_KEYS.add(dl_key)
                    task.set_item_status(message_id=message.id, status=DownloadStatus.DOWNLOADING)
                    await self.add_download_task(
                        chat_id=item.get('chat_id'),
                        link_type=item.get('link_type'),
                        link=item.get('link'),
                        message=message,
                        retry=item.get('retry'),
                        with_upload=item.get('with_upload'),
                        diy_download_type=item.get('diy_download_type')
                    )
                    dispatched = True
            except asyncio.CancelledError:
                if item is not None:
                    task: DownloadTask = DownloadTask.get(item.get('link'))
                    task.set_item_status(message_id=item.get('message').id, status=DownloadStatus.PENDING)
                    dl_key = DownloadTask.download_key(item.get('message'))
                    if dl_key is not None:
                        DownloadTask.DOWNLOADING_KEYS.discard(dl_key)
                raise
            except Exception as e:
                log.exception(_('Error dispatching tasks in the download scheduler due to "{error}"').format(
                    error=e
                ))
                if item is not None:  # 出错的任务直接出队,避免调度器反复重试同一条消息。
                    task: DownloadTask = DownloadTask.get(item.get('link'))
                    task.remove_item(message_id=item.get('message').id)
                    dl_key = DownloadTask.download_key(item.get('message'))
                    if dl_key is not None:
                        DownloadTask.DOWNLOADING_KEYS.discard(dl_key)
            if dispatched:
                continue
            self.event.clear()  # 等待任意任务完成以释放下载槽位,超时后重新检查队列避免空转。
            try:
                await asyncio.wait_for(self.event.wait(), timeout=0.5)
            except asyncio.TimeoutError:
                pass
