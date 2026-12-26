# coding=UTF-8
# Author:Gentlesprite
# Software:PyCharm
# File:download_type.py
from trmd import (
    log,
    console
)
from trmd.language import _
from trmd.handlers.callback_context import CallbackContext
from trmd.handlers.callback_handler import CallbackHandler
from trmd.enums import BotCallbackText


class DownloadTypeHandler(CallbackHandler):
    exact = (
        BotCallbackText.TOGGLE_DOWNLOAD_VIDEO,
        BotCallbackText.TOGGLE_DOWNLOAD_PHOTO,
        BotCallbackText.TOGGLE_DOWNLOAD_AUDIO,
        BotCallbackText.TOGGLE_DOWNLOAD_VOICE,
        BotCallbackText.TOGGLE_DOWNLOAD_ANIMATION,
        BotCallbackText.TOGGLE_DOWNLOAD_DOCUMENT,
        BotCallbackText.TOGGLE_DOWNLOAD_VIDEO_NOTE,
        BotCallbackText.TOGGLE_DOWNLOAD_LIVE_PHOTO
    )

    async def handle(self, ctx: CallbackContext) -> None:
        downloader = ctx.downloader
        query = ctx.query
        kb = ctx.kb
        try:
            if ctx.data == BotCallbackText.TOGGLE_DOWNLOAD_VIDEO:
                self.__toggle_download_type(downloader, 'video')
            elif ctx.data == BotCallbackText.TOGGLE_DOWNLOAD_PHOTO:
                self.__toggle_download_type(downloader, 'photo')
            elif ctx.data == BotCallbackText.TOGGLE_DOWNLOAD_AUDIO:
                self.__toggle_download_type(downloader, 'audio')
            elif ctx.data == BotCallbackText.TOGGLE_DOWNLOAD_VOICE:
                self.__toggle_download_type(downloader, 'voice')
            elif ctx.data == BotCallbackText.TOGGLE_DOWNLOAD_ANIMATION:
                self.__toggle_download_type(downloader, 'animation')
            elif ctx.data == BotCallbackText.TOGGLE_DOWNLOAD_DOCUMENT:
                self.__toggle_download_type(downloader, 'document')
            elif ctx.data == BotCallbackText.TOGGLE_DOWNLOAD_VIDEO_NOTE:
                self.__toggle_download_type(downloader, 'video_note')
            elif ctx.data == BotCallbackText.TOGGLE_DOWNLOAD_LIVE_PHOTO:
                self.__toggle_download_type(downloader, 'live_photo')
            downloader.user_config.config['download_type'] = downloader.user_config.download_type
            downloader.user_config.save_config(downloader.user_config.config)
            await kb.toggle_download_setting_button(downloader.user_config.config)
        except ValueError:
            await query.message.reply_text(_('⚠️Select at least one download type'))
        except Exception as e:
            await query.message.reply_text(_('Download type settings failed.\n(See the terminal for details)'))
            log.error(_('Download type settings failed due to "{error}"').format(error=e))

    @staticmethod
    def __toggle_download_type(downloader, param):
        if param in downloader.user_config.download_type:
            if len(downloader.user_config.download_type) == 1:
                raise ValueError
            f_s = _('Disable')
            downloader.user_config.download_type.remove(param)
        else:
            f_s = _('Enable')
            downloader.user_config.download_type.append(param)
        f_p = _('Download for "{f_s}" {param}.').format(f_s=f_s, param=param)
        console.log(f_p, style='#FF4689')
        log.info(f_p)
