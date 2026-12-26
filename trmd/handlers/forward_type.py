# coding=UTF-8
# Author:Gentlesprite
# Software:PyCharm
# File:forward_type.py
from trmd import (
    log,
    console
)
from trmd.language import _
from trmd.handlers.callback_context import CallbackContext
from trmd.handlers.callback_handler import CallbackHandler
from trmd.enums import BotCallbackText


class ForwardTypeHandler(CallbackHandler):
    exact = (
        BotCallbackText.TOGGLE_FORWARD_VIDEO,
        BotCallbackText.TOGGLE_FORWARD_PHOTO,
        BotCallbackText.TOGGLE_FORWARD_AUDIO,
        BotCallbackText.TOGGLE_FORWARD_VOICE,
        BotCallbackText.TOGGLE_FORWARD_ANIMATION,
        BotCallbackText.TOGGLE_FORWARD_DOCUMENT,
        BotCallbackText.TOGGLE_FORWARD_TEXT,
        BotCallbackText.TOGGLE_FORWARD_VIDEO_NOTE,
        BotCallbackText.TOGGLE_FORWARD_LIVE_PHOTO
    )

    async def handle(self, ctx: CallbackContext) -> None:
        downloader = ctx.downloader
        query = ctx.query
        kb = ctx.kb
        try:
            if ctx.data == BotCallbackText.TOGGLE_FORWARD_VIDEO:
                self.__toggle_forward_type(downloader, 'video')
            elif ctx.data == BotCallbackText.TOGGLE_FORWARD_PHOTO:
                self.__toggle_forward_type(downloader, 'photo')
            elif ctx.data == BotCallbackText.TOGGLE_FORWARD_AUDIO:
                self.__toggle_forward_type(downloader, 'audio')
            elif ctx.data == BotCallbackText.TOGGLE_FORWARD_VOICE:
                self.__toggle_forward_type(downloader, 'voice')
            elif ctx.data == BotCallbackText.TOGGLE_FORWARD_ANIMATION:
                self.__toggle_forward_type(downloader, 'animation')
            elif ctx.data == BotCallbackText.TOGGLE_FORWARD_DOCUMENT:
                self.__toggle_forward_type(downloader, 'document')
            elif ctx.data == BotCallbackText.TOGGLE_FORWARD_TEXT:
                self.__toggle_forward_type(downloader, 'text')
            elif ctx.data == BotCallbackText.TOGGLE_FORWARD_VIDEO_NOTE:
                self.__toggle_forward_type(downloader, 'video_note')
            elif ctx.data == BotCallbackText.TOGGLE_FORWARD_LIVE_PHOTO:
                self.__toggle_forward_type(downloader, 'live_photo')
            downloader.gc.save_config(downloader.gc.config)
            await kb.toggle_forward_setting_button(downloader.gc.config)
        except ValueError:
            await query.message.reply_text(_('⚠️Select at least one forward type'))
        except Exception as e:
            await query.message.reply_text(_('Forward settings failed.\n(See the terminal for details)'))
            log.error(_('Forward settings failed due to "{error}"').format(error=e))

    @staticmethod
    def __toggle_forward_type(downloader, param):
        forward_type = downloader.gc.config.get('forward_type', downloader.gc.default_forward_type_nesting)
        status = downloader.gc.get_nesting_config(
            default_nesting=downloader.gc.default_forward_type_nesting, param='forward_type', nesting_param=param)
        if list(forward_type.values()).count(True) == 1 and status:
            raise ValueError
        forward_type[param] = not status
        f_s = _('Disable') if status else _('Enable')
        f_p = _('Forward for "{f_s}" {param}.').format(f_s=f_s, param=param)
        console.log(f_p, style='#FF4689')
        log.info(f_p)
