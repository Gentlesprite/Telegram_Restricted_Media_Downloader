# coding=UTF-8
# Author:Gentlesprite
# Software:PyCharm
# File:send_media.py
from pyrogram import (
    raw,
    utils
)

from trmd import log
from trmd.language import _
from trmd.types import UploadTask
from trmd.enums import UploadStatus


class SendMedia:
    async def send_media(
            self,
            media: raw.types.InputMediaDocument,
            upload_task: UploadTask
    ):
        """发送单条媒体消息。"""
        try:
            chat_id = upload_task.chat_id
            caption = upload_task.caption or ''
            caption_entities = upload_task.caption_entities
            entities = caption_entities or None
            await self.client.invoke(
                raw.functions.messages.SendMedia(
                    peer=await self.client.resolve_peer(chat_id),
                    media=media,
                    random_id=self.client.rnd_id(),
                    **await utils.parse_text_entities(
                        self.client,
                        text=caption,
                        parse_mode=None,
                        entities=entities
                    )
                )
            )
            upload_task.status = UploadStatus.SENT
            self.valid_link_cache = {k: v for k, v in self.valid_link_cache.items() if v != chat_id}
            log.info(_('[Upload Worker] Single message sent, [Channel]: "{chat_id}"').format(
                chat_id=chat_id
            ))
        except Exception as e:
            log.error(_('[Upload Worker] Failed to send a single message due to "{error}"').format(
                error=e
            ), exc_info=True)
