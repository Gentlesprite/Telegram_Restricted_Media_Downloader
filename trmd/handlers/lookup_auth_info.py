# coding=UTF-8
# Author:Gentlesprite
# Software:PyCharm
# File:lookup_auth_info.py
from trmd import log
from trmd.language import _
from trmd.handlers.callback_context import CallbackContext
from trmd.handlers.callback_handler import CallbackHandler
from trmd.methods.bot.require_root import RequireRoot
from trmd.enums import BotCallbackText


class LookupAuthInfoHandler(CallbackHandler):
    exact = (BotCallbackText.LOOKUP_AUTH_INFO,)

    async def handle(self, ctx: CallbackContext) -> None:
        downloader = ctx.downloader
        query = ctx.query
        if await RequireRoot.require_root(downloader, query):
            return None
        # 直接编辑当前消息展示授权用户列表,不再另发一条。
        try:
            await downloader.show_authorized_users(
                client=downloader.bot,
                message=query.message,
                target=query.from_user.id,
                edit_message=query.message
            )
        except Exception as e:
            await query.message.reply_text(_('Failed to view authorized users.\n(See the terminal for details)'))
            log.error(_('Failed to send the view-authorized-users command due to "{error}"').format(
                error=e
            ))
