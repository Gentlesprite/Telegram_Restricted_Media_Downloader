# coding=UTF-8
# Author:Gentlesprite
# Software:PyCharm
# File:download_media_from_links.py
import asyncio

from typing import Union

from trmd import (
    log,
    console,
    FORWARD_LIMIT
)
from trmd.language import _
from trmd.types.application import Application
from trmd.remote import rc
from trmd.uploader import TRMDUploader
from trmd.client import TRMDClient
from trmd.types.download_task import DownloadTask
from trmd.handlers import CallbackData
from trmd.stdio import ConnectionStatus
from trmd.storage import build_storage_database
from trmd.utils import (
    LimitCall,
    get_my_id,
    js_referral,
    check_bot_session
)


class DownloadMediaFromLinks:
    async def _download_media_from_links(self) -> None:
        if self.web.downloader is None:
            self.web.downloader = self
            self.web.has_bot = bool(self.user_config.bot_token)
            self.web.init_login(self)
            self.web.start_login()
        if not self.web.start():
            raise SystemExit(1)
        # 先打开网页记录数据库,保证前端在phase=connected跳转首屏时has_storage已为真,避免记录侧边栏延迟显示。
        # 保存目录使用telegram的会话目录;打开失败时放弃记录功能,不影响下载与上传。
        self.storage_database = build_storage_database(work_directory=self.user_config.work_directory)
        if not await self.storage_database.open():
            self.storage_database = None
        await self.client.authorize_web(self.web)
        remote_config: dict = await rc.read()
        self.my_id = await get_my_id(self.client)
        await js_referral(
            me_id=str(self.my_id),
            client=self.client,
            remote_config=remote_config
        )
        self.pb.progress.start()  # v1.1.8修复登录输入手机号不显示文本问题。
        ConnectionStatus.start()
        if self.user_config.bot_token:
            bot_client = TRMDClient(
                name=self.BOT_NAME,
                api_hash=self.user_config.api_hash,
                api_id=self.user_config.api_id,
                bot_token=self.user_config.bot_token,
                workdir=self.user_config.work_directory,
                proxy=self.user_config.proxy if self.user_config.enable_proxy else None,
                app_version=Application.APP_VERSION,
                device_model=Application.DEVICE_MODEL
            )
            check_bot_session(bot_client, with_delete=True)  # 启动前校正会话,避免旧会话导致新token不生效。
            result = await self.start_bot(self.client, bot_client)
            console.log(result, style='#B1DB74' if self.is_bot_running else '#FF4689')
            if self.is_bot_running:
                self.uploader = TRMDUploader(downloader=self)
                self.cd = CallbackData()
                self.forward_limit_call = LimitCall(max_limit_call_times=FORWARD_LIMIT)
                if self.gc.upload_delete:
                    console.log(
                        _('When using forward (/forward), listen-and-forward (/listen_forward), upload (/upload), or recursive upload (/upload_r):\nWhen "restricted forwarding" is detected, "download-then-upload" is used automatically, and local files are deleted afterwards.\nTo disable it, go to the bot [Help page] -> [Settings] -> [Upload settings].\n'),
                        style='#FF4689'
                    )
        self.is_running = True
        self.running_log.add(self.is_running)
        self.scheduler = self.loop.create_task(self._download_scheduler())  # 启动下载调度器,由调度器统一派发排队中的任务。
        links: Union[set, None] = self._process_links(link=self.user_config.links)
        # 将初始任务添加到队列中。
        [await self.loop.create_task(self.create_download_task(message_ids=link, retry=None)) for link in
         sorted(links)] if links else None
        # 处理队列中的任务与机器人事件。
        while (
                not self.queue.empty()
                or self.is_bot_running
                or DownloadTask.has_task()
                or self.pending_retry_tasks
        ):
            if self.queue.empty():
                await asyncio.sleep(0.5)  # 队列为空时等待调度器派发任务,避免阻塞在队列获取上。
                continue
            result = await self.queue.get()
            try:
                await result
            except asyncio.CancelledError:
                pass  # 网页取消会cancel下载协程,此处仅吞掉冒泡,收尾由完成回调负责。
            except PermissionError as e:
                log.error(_(
                    'File permission error while processing download task: possibly the temporary '
                    'file/save directory is read-only, the file is locked by another process, or the '
                    'current user has no write permission due to "{error}"').format(
                    error=e))
            except Exception as e:
                log.error(_('Error processing queue due to "{error}"').format(
                    error=e
                ), exc_info=True)
        await self.queue.join()  # 等待所有任务完成。
