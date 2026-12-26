# coding=UTF-8
# Author:Gentlesprite
# Software:PyCharm
# File:shutdown.py
from trmd import (
    log,
    console
)
from trmd.language import _
from trmd.handlers.callback_context import CallbackContext
from trmd.handlers.callback_handler import CallbackHandler
from trmd.enums import BotCallbackText


class ShutdownHandler(CallbackHandler):
    exact = (BotCallbackText.SHUTDOWN,)

    async def handle(self, ctx: CallbackContext) -> None:
        downloader = ctx.downloader
        query = ctx.query
        kb = ctx.kb
        try:
            downloader.user_config.config['is_shutdown'] = not downloader.user_config.config.get('is_shutdown')
            downloader.user_config.save_config(downloader.user_config.config)
            s_s = _('Enable') if downloader.user_config.config.get('is_shutdown') else _('Disabled')
            s_p = _('Shut down on exit {s_s}.').format(s_s=s_s)
            log.info(s_p)
            console.log(s_p, style='#FF4689')
            await kb.toggle_setting_button(global_config=downloader.gc.config,
                                           user_config=downloader.user_config.config)
        except Exception as e:
            await query.message.reply_text(
                _('Failed to enable or disable auto shutdown.\n(See the terminal for details)'))
            log.error(_('Failed to enable or disable auto shutdown due to "{error}"').format(
                error=e
            ))
