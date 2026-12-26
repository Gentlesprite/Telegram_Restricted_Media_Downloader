# coding=UTF-8
# Author:Gentlesprite
# Software:PyCharm
# File:get_storage.py
import asyncio

from typing import Union
from asyncio import AbstractEventLoop

from trmd import log
from trmd.language import _


class GetStorage:
    def get_storage(self, storage_type: str = '') -> list:
        """读取网页下载/上传存储。

        读取动作需要投递到下载器的事件循环中执行(数据库连接由循环线程持有),
        与移除监听一致:通过run_coroutine_threadsafe投递并等待结果。
        数据库内部会先按目录mtime捷径做一次存在性校验,不存在的条目直接丢弃。
        返回该类型的全部记录;分页与按频道分组由前端完成。

        Args:
            storage_type: 记录类型,download为下载存储,upload为上传存储,为空时返回全部记录。

        Returns:
            list: 记录的展示信息。
        """
        if self.downloader is None:
            return []
        storage_db = getattr(self.downloader, 'storage_database', None)
        if storage_db is None:
            return []
        loop: Union[AbstractEventLoop, None] = getattr(self.downloader, 'loop', None)
        if loop is None or not loop.is_running():
            return []
        try:
            future = asyncio.run_coroutine_threadsafe(
                storage_db.get_storages(storage_type=storage_type or None),
                loop
            )
            storages: list = future.result(timeout=self.STORAGE_TIMEOUT)
        except Exception as e:
            log.debug(_('Failed to get web records due to "{error}"').format(error=e))
            return []
        self._fill_storage_chat_names(storages)  # 先把缓存里已有的标题补进记录,展示即为"标题(ID)"。
        return [self.format_storage(storage) for storage in storages]
