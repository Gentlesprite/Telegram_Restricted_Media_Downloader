# coding=UTF-8
# Author:Gentlesprite
# Software:PyCharm
# File:add_web_storage.py
import asyncio

from trmd import log
from trmd.language import _
from trmd.storage import TRMDStorage


class AddWebStorage:
    def add_web_storage(self, storage: TRMDStorage) -> None:
        """登记网页下载/上传存储。

        存储属于辅助操作:投递落库任务时出错只记日志,绝不影响下载与上传主流程。
        """

        if self.storage_database is None:
            return
        try:
            task = asyncio.create_task(self.storage_database.add_storage(storage))
            self.pending_storage_tasks.add(task)
            task.add_done_callback(self.pending_storage_tasks.discard)
        except Exception as e:
            log.warning(_('Failed to register web storage due to "{error}"').format(error=e))
