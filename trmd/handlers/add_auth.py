# coding=UTF-8
# Author:Gentlesprite
# Software:PyCharm
# File:add_auth.py
import pyrogram
from pyrogram.errors.exceptions.bad_request_400 import MessageNotModified

from trmd.language import _
from trmd.utils import rich_text
from trmd.handlers.callback_context import CallbackContext
from trmd.handlers.callback_handler import CallbackHandler
from trmd.methods.bot.require_root import RequireRoot
from trmd.methods.keyboard.single_button import SingleButton
from trmd.enums import (
    BotButton,
    BotCallbackText
)


class AddAuthHandler(CallbackHandler):
    exact = (BotCallbackText.AUTH,)

    async def handle(self, ctx: CallbackContext) -> None:
        downloader = ctx.downloader
        query = ctx.query
        if await RequireRoot.require_root(downloader, query):
            return None
        # 打开输入模式,提示root发送待授权用户ID或@用户名,并支持取消。
        try:
            await query.message.edit_text(
                rich_message=pyrogram.types.InputRichMessage(
                    blocks=[
                        pyrogram.types.InputRichBlockSectionHeading(
                            text=rich_text(_('➕Enter the 「ID」 or 「@username」 of the user to authorize:')),
                            size=3
                        ),
                        *SingleButton.single_button(
                            text=BotButton.CANCEL,
                            callback_data=BotCallbackText.CANCEL_AUTH_INPUT
                        )
                    ],
                    skip_entity_detection=True
                )
            )
        except MessageNotModified:
            pass
        downloader.add_auth_mode_handler(
            chat_id=query.from_user.id,
            callback_query=query,
            enable=True
        )
