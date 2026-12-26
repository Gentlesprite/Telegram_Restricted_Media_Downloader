# coding=UTF-8
# Author:Gentlesprite
# Software:PyCharm
# File:adjust_client_semaphores.py
from trmd import log
from trmd.language import _


class AdjustClientSemaphores:
    def _adjust_client_semaphores(self, download: int, upload: int) -> None:
        """按新的并发数调整客户端传输信号量的额度。

        只调整额度而不是新建信号量:新建会丢弃正在传输所占用的名额,导致"旧的活跃数 + 新的额度"
        叠加超限。调整额度时正在进行的传输仍在同一个闸门内,降低并发后新的传输会排队等待。

        Args:
            download: 最大下载并发数。
            upload: 最大上传并发数。
        """
        client = getattr(self.downloader, 'client', None)
        if client is None:
            return
        try:
            # 2.2.27移除了Client.loop属性,改用下载器持有的事件循环(同__remove_listen处),
            # 保持跨线程call_soon_threadsafe语义,不退化为在web线程直接改信号量额度。
            loop = getattr(getattr(self, 'downloader', None), 'loop', None)

            def adjust() -> None:
                client.get_file_semaphore.set_limit(download)
                client.save_file_semaphore.set_limit(upload)

            if loop is not None and hasattr(loop, 'call_soon_threadsafe'):
                loop.call_soon_threadsafe(adjust)
            else:
                adjust()
        except Exception as e:
            log.warning(_('Failed to update the concurrency semaphore at runtime due to "{error}"').format(
                error=e
            ))
