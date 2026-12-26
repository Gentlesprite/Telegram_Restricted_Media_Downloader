# coding=UTF-8
# Author:Gentlesprite
# Software:PyCharm
# File:show_auth_menu.py
from typing import Union

import pyrogram
from pyrogram.errors.exceptions.bad_request_400 import MessageNotModified

from trmd.language import _
from trmd.utils import rich_text
from trmd.enums import (
    BotButton,
    BotCallbackText
)


class ShowAuthMenu:
    @staticmethod
    async def show_auth_menu(
            client: pyrogram.Client,
            message: pyrogram.types.Message,
            edit_message: Union[pyrogram.types.Message, None] = None
    ) -> None:
        """/auth 入口选项面板:先给一排按钮,点'查看授权列表'才展示用户列表。"""
        auth_button_blocks = [
            pyrogram.types.InputRichBlockButtons(buttons=[
                pyrogram.types.RichMessageButton(
                    text=BotButton.AUTH,
                    callback_data=BotCallbackText.AUTH
                ),
                pyrogram.types.RichMessageButton(
                    text=BotButton.VIEW_AUTH_LIST,
                    callback_data=BotCallbackText.VIEW_AUTH_LIST
                )
            ]),
            pyrogram.types.InputRichBlockButtons(buttons=[
                pyrogram.types.RichMessageButton(
                    text=BotButton.HELP_PAGE,
                    callback_data=BotCallbackText.MENU_BACK
                )
            ])
        ]
        text = _('🔐「Authorized users」management')
        if edit_message is not None:
            try:
                await edit_message.edit_text(
                    rich_message=pyrogram.types.InputRichMessage(
                        blocks=[
                            pyrogram.types.InputRichBlockSectionHeading(
                                text=rich_text(text),
                                size=2
                            ),
                            *auth_button_blocks
                        ],
                        skip_entity_detection=True
                    )
                )
            except MessageNotModified:
                pass
        else:
            await client.send_rich_message(
                chat_id=message.from_user.id,
                rich_message=pyrogram.types.InputRichMessage(
                    blocks=[
                        pyrogram.types.InputRichBlockSectionHeading(
                            text=rich_text(text),
                            size=2
                        ),
                        *auth_button_blocks
                    ],
                    skip_entity_detection=True
                )
            )
