# coding=UTF-8
# Author:Gentlesprite
# Software:PyCharm
# File:listen_info.py
from trmd import log
from trmd.language import _
from trmd.handlers.callback_context import CallbackContext
from trmd.handlers.callback_handler import CallbackHandler
from trmd.enums import BotCallbackText


class ListenInfoHandler(CallbackHandler):
    exact = (BotCallbackText.LOOKUP_LISTEN_INFO,)

    async def handle(self, ctx: CallbackContext) -> None:
        downloader = ctx.downloader
        query = ctx.query
        # 直接编辑当前消息展示监听信息,不再另发一条(也规避向机器人会话发送消息的限制)。
        try:
            await downloader.listen_info(
                client=downloader.bot,
                message=query.message,
                target=query.from_user.id,
                edit_message=query.message
            )
        except Exception as e:
            await query.message.reply_text(_('Failed to view listen info.\n(See the terminal for details)'))
            log.error(_('Failed to send the view-listen-info command due to "{error}"').format(
                error=e
            ))
