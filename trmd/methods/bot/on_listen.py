# coding=UTF-8
# Author:Gentlesprite
# Software:PyCharm
# File:on_listen.py
from typing import (
    Dict,
    Union
)

import pyrogram
from pyrogram.types.messages_and_media import ReplyParameters

from trmd.language import _
from trmd.utils import safe_message
from trmd.enums import (
    BotMessage,
    BotCommandText
)


class OnListen:
    async def on_listen(
            self,
            client: pyrogram.Client,
            message: pyrogram.types.Message
    ) -> Union[Dict[str, list], None]:
        text: str = message.text
        args: list = text.split()
        command: str = args[0]
        links: list = args[1:]
        if text.startswith('/listen_download'):
            if len(args) == 1:
                await self.start_command_guide(message=message, command=BotCommandText.LISTEN_DOWNLOAD[0])
                return None
            last_message: Union[pyrogram.types.Message, str, None] = None
            invalid_links: list = []
            for link in links:
                if not link.startswith('https://t.me/'):
                    invalid_links.append(link)
                    if not last_message:
                        last_message = await client.send_message(
                            chat_id=message.from_user.id,
                            reply_parameters=ReplyParameters(message_id=message.id),
                            text=BotMessage.INVALID
                        )
                    last_message: Union[pyrogram.types.Message, str, None] = await self.safe_edit_message(
                        client=client,
                        message=message,
                        last_message_id=last_message.id,
                        text=safe_message(f'{last_message.text}\n{link}'),
                        entities=last_message.entities
                    )
                for meta in self.listen_forward_chat:
                    listen_link, target_link = meta.split()
                    if listen_link == link:
                        invalid_links.append(listen_link)
                        if not last_message:
                            last_message = await client.send_message(
                                chat_id=message.from_user.id,
                                reply_parameters=ReplyParameters(message_id=message.id),
                                text=_(
                                    '❌The same channel cannot have two listeners at the same time.\n(You have created a listen-and-forward for the following link with `/listen_forward`)')
                            )
                        last_message: Union[pyrogram.types.Message, str, None] = await self.safe_edit_message(
                            client=client,
                            message=message,
                            last_message_id=last_message.id,
                            text=safe_message(f'{last_message.text}\n{listen_link}'),
                            entities=last_message.entities
                        )

            if invalid_links:
                for ivl in invalid_links:
                    if ivl in links:
                        links.remove(ivl)
                if not links:
                    await self.safe_edit_message(
                        client=client,
                        message=message,
                        last_message_id=last_message.id,
                        text=_('❌No valid link found')
                    )
                    return None
            links: list = list(set(links))

        elif text.startswith('/listen_forward'):
            e: str = ''
            len_args: int = len(args)
            if len_args != 3:
                if len_args == 1:
                    await self.start_command_guide(message=message, command=BotCommandText.LISTEN_FORWARD[0])
                    return None
                elif len_args == 2:
                    e: str = _('Command is missing the forward channel')
                await client.send_message(
                    chat_id=message.from_user.id,
                    reply_parameters=ReplyParameters(message_id=message.id),
                    text=_(
                        '❌{error}\n⬇️Syntax below\n`/listen_forward listen_channel forward_channel`\n⬇️Use\n`/listen_forward https://t.me/A https://t.me/B`\n').format(
                        error=e
                    )
                )
                return None
            listen_link: str = args[1]
            target_link: str = args[2]
            if listen_link in self.listen_download_chat:
                await client.send_message(
                    chat_id=message.from_user.id,
                    reply_parameters=ReplyParameters(message_id=message.id),
                    text=_('❌The same channel cannot have two listeners\n'
                           '(You have created a listen download for the following link with '
                           '`/listen_download`)\n{link}').format(link=listen_link)
                )
                return None
            if not listen_link.startswith('https://t.me/') and listen_link not in ('me', 'self'):
                e = _('Invalid listen channel link')
            if not target_link.startswith('https://t.me/') and target_link not in ('me', 'self'):
                e = _('Invalid forward channel link')
            if e != '':
                await client.send_message(
                    chat_id=message.from_user.id,
                    reply_parameters=ReplyParameters(message_id=message.id),
                    text=_(
                        '❌{error}\n⬇️Syntax below\n`/listen_forward listen_channel forward_channel`\n⬇️Use\n`/listen_forward https://t.me/A https://t.me/B`\n').format(
                        error=e
                    )
                )
                return None
        return {'command': command, 'links': links}
