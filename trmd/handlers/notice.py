# coding=UTF-8
# Author:Gentlesprite
# Software:PyCharm
# File:notice.py
from trmd import (
    log,
    console
)
from trmd.language import _
from trmd.handlers.callback_context import CallbackContext
from trmd.handlers.callback_handler import CallbackHandler
from trmd.enums import BotCallbackText


class NoticeHandler(CallbackHandler):
    exact = (BotCallbackText.NOTICE,)

    async def handle(self, ctx: CallbackContext) -> None:
        downloader = ctx.downloader
        query = ctx.query
        kb = ctx.kb
        try:
            downloader.gc.config[BotCallbackText.NOTICE] = not downloader.gc.config.get(BotCallbackText.NOTICE)
            downloader.gc.save_config(downloader.gc.config)
            n_s = _('Enable') if downloader.gc.config.get(BotCallbackText.NOTICE) else _('Disabled')
            n_p = _('Startup notice {n_s}.').format(n_s=n_s)
            log.info(n_p)
            console.log(n_p, style='#FF4689')
            await kb.toggle_setting_button(global_config=downloader.gc.config,
                                           user_config=downloader.user_config.config)
        except Exception as e:
            await query.message.reply_text(
                _('Failed to enable or disable bot message notifications.\n(See the terminal for details)'))
            log.error(_('Failed to enable or disable bot message notifications due to "{error}"').format(
                error=e
            ))
