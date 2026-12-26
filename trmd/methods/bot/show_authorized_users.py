# coding=UTF-8
# Author:Gentlesprite
# Software:PyCharm
# File:show_authorized_users.py
from typing import Union

import pyrogram
from pyrogram.errors.exceptions.bad_request_400 import MessageNotModified
from pyrogram.types.messages_and_media import ReplyParameters

from trmd.language import _
from trmd.utils import rich_text


class ShowAuthorizedUsers:
    async def show_authorized_users(
            self,
            client: pyrogram.Client,
            message: pyrogram.types.Message,
            target: Union[int, None] = None,
            edit_message: Union[pyrogram.types.Message, None] = None
    ) -> None:
        """展示当前已授权的额外用户列表。edit_message 非空时(按钮点击)直接编辑该消息。"""
        users = self.gc.authorized_users
        chat_id = target if target is not None else message.from_user.id
        auth_blocks = self.menu_keyboard('auth')

        if not users:
            text = _('🌫️No additional authorized users; only 「root」 can use the bot.')
        else:
            lines = '\n'.join(str(u) for u in users)
            text = _('👥The following 「ID」s are authorized:\n`{lines}`').format(lines=lines)
        heading = pyrogram.types.InputRichBlockSectionHeading(text=rich_text(text), size=3)
        if edit_message is not None:
            try:
                await edit_message.edit_text(
                    rich_message=pyrogram.types.InputRichMessage(
                        blocks=[heading, *auth_blocks],
                        skip_entity_detection=True
                    )
                )
            except MessageNotModified:
                pass
        else:
            await client.send_rich_message(
                chat_id=chat_id,
                reply_parameters=ReplyParameters(message_id=message.id),
                rich_message=pyrogram.types.InputRichMessage(
                    blocks=[heading],
                    skip_entity_detection=True
                )
            )
