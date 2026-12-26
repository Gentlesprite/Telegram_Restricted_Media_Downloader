# coding=UTF-8
# Author:Gentlesprite
# Software:PyCharm
# File:cancel_auth_input.py
import pyrogram
from pyrogram.errors.exceptions.bad_request_400 import MessageNotModified

from trmd.language import _
from trmd.handlers.callback_context import CallbackContext
from trmd.handlers.callback_handler import CallbackHandler
from trmd.enums import BotCallbackText


class CancelAuthInputHandler(CallbackHandler):
    exact = (BotCallbackText.CANCEL_AUTH_INPUT,)

    async def handle(self, ctx: CallbackContext) -> None:
        downloader = ctx.downloader
        query = ctx.query
        # 关闭添加授权用户输入模式,无论是否root都安全(无该用户handler时为空操作)。
        downloader.add_auth_mode_handler(
            chat_id=query.from_user.id,
            callback_query=query,
            enable=False
        )
        try:
            await query.message.edit_text(
                rich_message=pyrogram.types.InputRichMessage(
                    blocks=[
                        pyrogram.types.InputRichBlockSectionHeading(
                            text=_('🔐「Authorized users」management'),
                            size=2
                        ),
                        *downloader.menu_keyboard('auth')
                    ],
                    skip_entity_detection=True
                )
            )
        except MessageNotModified:
            pass
