# coding=UTF-8
# Author:Gentlesprite
# Software:PyCharm
# File:back.py
import pyrogram
from pyrogram.errors.exceptions.bad_request_400 import MessageNotModified

from trmd.utils import rich_text
from trmd.handlers.callback_context import CallbackContext
from trmd.handlers.callback_handler import CallbackHandler
from trmd.enums import BotCallbackText


class BackHandler(CallbackHandler):
    exact = (BotCallbackText.BACK_HELP, BotCallbackText.BACK_TABLE)

    async def handle(self, ctx: CallbackContext) -> None:
        downloader = ctx.downloader
        query = ctx.query
        if ctx.data == BotCallbackText.BACK_HELP:
            meta = await downloader.help()
            try:
                await query.message.edit_text(
                    rich_message=pyrogram.types.InputRichMessage(blocks=meta.get('blocks'))
                )
            except MessageNotModified:
                pass
        elif ctx.data == BotCallbackText.BACK_TABLE:
            meta = await downloader.table()
            try:
                await query.message.edit_text(
                    rich_message=pyrogram.types.InputRichMessage(
                        blocks=[
                            pyrogram.types.InputRichBlockSectionHeading(
                                text=rich_text(meta.get('text', '')),
                                size=2
                            ),
                            *meta.get('button_blocks', [])
                        ],
                        skip_entity_detection=True
                    )
                )
            except MessageNotModified:
                pass
