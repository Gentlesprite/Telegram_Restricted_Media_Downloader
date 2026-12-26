# coding=UTF-8
# Author:Gentlesprite
# Software:PyCharm
# File:menu_button.py
import pyrogram
from pyrogram.errors.exceptions.bad_request_400 import MessageNotModified

from trmd.handlers.callback_context import CallbackContext
from trmd.handlers.callback_handler import CallbackHandler
from trmd.enums import (
    BotButton,
    BotCallbackText
)


class MenuButtonHandler(CallbackHandler):
    exact = (
        BotCallbackText.MENU_DOWNLOAD,
        BotCallbackText.MENU_LISTEN,
        BotCallbackText.MENU_UPLOAD,
        BotCallbackText.MENU_AUTH,
        BotCallbackText.MENU_BACK
    )

    async def handle(self, ctx: CallbackContext) -> None:
        downloader = ctx.downloader
        query = ctx.query
        data = ctx.data
        if data == BotCallbackText.MENU_DOWNLOAD:
            try:
                await query.edit_message_text(
                    rich_message=pyrogram.types.InputRichMessage(
                        blocks=[
                            pyrogram.types.InputRichBlockSectionHeading(
                                text=BotButton.DOWNLOAD_MENU_TITLE,
                                size=2
                            ),
                            *downloader.menu_keyboard('download')
                        ],
                        skip_entity_detection=True
                    )
                )
            except MessageNotModified:
                pass
            return None
        elif data == BotCallbackText.MENU_LISTEN:
            try:
                await query.edit_message_text(
                    rich_message=pyrogram.types.InputRichMessage(
                        blocks=[
                            pyrogram.types.InputRichBlockSectionHeading(
                                text=BotButton.LISTEN_MENU_TITLE,
                                size=2
                            ),
                            *downloader.menu_keyboard('listen')
                        ],
                        skip_entity_detection=True
                    )
                )
            except MessageNotModified:
                pass
            return None
        elif data == BotCallbackText.MENU_UPLOAD:
            try:
                await query.edit_message_text(
                    rich_message=pyrogram.types.InputRichMessage(
                        blocks=[
                            pyrogram.types.InputRichBlockSectionHeading(
                                text=BotButton.UPLOAD_MENU_TITLE,
                                size=2
                            ),
                            *downloader.menu_keyboard('upload')
                        ],
                        skip_entity_detection=True
                    )
                )
            except MessageNotModified:
                pass
            return None
        elif data == BotCallbackText.MENU_AUTH:
            await downloader.show_auth_menu(
                client=downloader.bot,
                message=query.message,
                edit_message=query.message
            )
            return None
        elif data == BotCallbackText.MENU_BACK:
            menu = await downloader.help(user_id=query.from_user.id)
            try:
                await query.edit_message_text(
                    rich_message=pyrogram.types.InputRichMessage(blocks=menu.get('blocks'))
                )
            except MessageNotModified:
                pass
            return None
        else:
            return None
