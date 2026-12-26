# coding=UTF-8
# Author:Gentlesprite
# Software:PyCharm
# File:listen_download.py
import pyrogram

from trmd import log
from trmd.language import _


class ListenDownload:
    async def listen_download(
            self,
            client: pyrogram.Client,
            message: pyrogram.types.Message
    ):
        try:
            # 归属给创建该监听的人,使其收到下载完成通知。
            owner = self.listen_download_chat_owner.get(getattr(getattr(message, 'chat', None), 'id', None))
            await self.create_download_task(message_ids=message.link, single_link=True, owner=owner)
        except Exception as e:
            log.exception(_('Error in listen download due to "{error}"').format(error=e))
