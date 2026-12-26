# coding=UTF-8
# Author:Gentlesprite
# Software:PyCharm
# File:fill_storage_chat_names.py
import asyncio

from typing import Union
from asyncio import AbstractEventLoop

from trmd import log
from trmd.language import _
from trmd.utils import ChatInfo


class FillStorageChatNames:
    def _fill_storage_chat_names(self, storages: list) -> None:
        """把ChatInfo缓存中已有的标题补到记录上,并异步回写数据库。

        写入记录时若缓存未命中,chat_name为空,之后该频道被任何下载或上传流程
        缓存过标题;此处读取时补全,让历史记录也显示"标题(ID)"而非裸ID。
        回写只投递不等待,失败不影响本次展示;同一频道只补一次。
        """
        storage_db = getattr(self.downloader, 'storage_database', None)
        loop: Union[AbstractEventLoop, None] = getattr(self.downloader, 'loop', None)
        if storage_db is None or loop is None or not loop.is_running():
            return
        pending: dict = {}
        for storage in storages:
            chat_id: str = str(storage.chat_id or '')
            if not chat_id or storage.chat_name or chat_id in self.filled_chat_ids:
                continue
            title: str = ChatInfo.get(chat_id)
            if title:
                storage.chat_name = title
                pending[chat_id] = title
        if not pending:
            return
        self.filled_chat_ids.update(pending.keys())
        try:
            asyncio.run_coroutine_threadsafe(storage_db.update_chat_names(pending), loop)
        except Exception as e:
            log.debug(_('Failed to write back the channel title in web records due to "{error}"').format(
                error=e
            ))
