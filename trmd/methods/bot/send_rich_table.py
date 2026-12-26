# coding=UTF-8
# Author:Gentlesprite
# Software:PyCharm
# File:send_rich_table.py
import pyrogram

from trmd import log
from trmd.language import _


class SendRichTable:
    async def send_rich_table(self, message: pyrogram.types.Message, chunks: list) -> None:
        """通过机器人将统计表的Markdown分片逐条发送,规避富文本长度上限。"""
        if self.bot is None or not chunks:
            return None
        chat_id: int = message.chat.id
        for index, chunk in enumerate(chunks, start=1):
            try:
                await self.bot.send_rich_message(
                    chat_id=chat_id,
                    rich_message=pyrogram.types.InputRichMessage(markdown=chunk)
                )
            except Exception as e:
                log.error(_('Failed to send statistics table via bot (part {index}) due to "{error}"').format(
                    index=index,
                    error=e
                ))
