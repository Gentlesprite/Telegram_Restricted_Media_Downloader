# coding=UTF-8
# Author:Gentlesprite
# Software:PyCharm
# File:wake_upload_waiters.py
from trmd import log
from trmd.language import _


class WakeUploadWaiters:
    def _wake_upload_waiters(self) -> None:
        """唤醒排队等待上传名额的任务,让它们按新的并发上限重新检查。

        上传任务用uploader.event.wait()阻塞等待名额,该事件只在一次上传结束(成功或失败)时被set;
        因此只修改max_upload_task并不会唤醒它们,队列里已排队的任务会一直睡着,直到下次有上传结束
        或新命令进来才开始——表现为"改了并发但当前上传数不变"。
        """
        uploader = getattr(self.downloader, 'uploader', None)
        if uploader is None:
            return
        loop = getattr(self.downloader, 'loop', None)
        if loop is None or not loop.is_running():
            return  # 没有运行中的事件循环就不会有任务在等待,且跨线程操作asyncio对象并不安全。
        try:
            loop.call_soon_threadsafe(lambda: uploader.notify_waiters())
        except Exception as e:
            log.warning(_('Failed to wake up queued upload tasks due to "{error}"').format(
                error=e
            ))
