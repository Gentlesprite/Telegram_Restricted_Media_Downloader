# coding=UTF-8
# Author:Gentlesprite
# Software:PyCharm
# File:get_download_link_from_bot.py
from typing import (
    Dict,
    Union
)

import pyrogram
from pyrogram.types.messages_and_media import ReplyParameters

from trmd.language import _
from trmd.enums import BotCommandText


class GetDownloadLinkFromBot:
    async def get_download_link_from_bot(
            self,
            client: pyrogram.Client,
            message: pyrogram.types.Message,
            with_upload: Union[dict, None] = None,
            owner: Union[int, None] = None
    ) -> Union[Dict[str, Union[set, pyrogram.types.Message]], None]:
        if message.id in self.command_processed:
            return None
        requester: int = owner if owner is not None else message.from_user.id
        text: str = message.text
        if text == '/download':
            await self.start_command_guide(message=message, command=BotCommandText.DOWNLOAD[0])
            return None
        elif text.startswith('https://t.me/'):
            if text[len('https://t.me/'):].count('/') >= 1:
                text = f'/download {text}'
                return await self.parse_download_command(text, client, message, requester, with_upload)
            else:
                await client.send_message(
                    chat_id=requester,
                    reply_parameters=ReplyParameters(message_id=message.id),
                    text=_('⬇️Use the following command to assign a download task\n`/download https://t.me/x/x`'),
                    link_preview_options=self.LINK_PREVIEW_OPTIONS
                )
        elif len(text) <= 25 or text == '/download https://t.me/x/x' or text.endswith('.txt'):
            await self.help(client, message)
            await client.send_message(
                chat_id=requester,
                reply_parameters=ReplyParameters(message_id=message.id),
                text=_('❌Link error.\nPlease check the help and retry.'),
                link_preview_options=self.LINK_PREVIEW_OPTIONS
            )
        else:
            return await self.parse_download_command(text, client, message, requester, with_upload)
