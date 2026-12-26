# coding=UTF-8
# Author:Gentlesprite
# Software:PyCharm
# File:upload_download_setting.py
from trmd import (
    log,
    console
)
from trmd.language import _
from trmd.handlers.callback_context import CallbackContext
from trmd.handlers.callback_handler import CallbackHandler
from trmd.enums import BotCallbackText


class UploadDownloadSettingHandler(CallbackHandler):
    exact = (BotCallbackText.UPLOAD_DOWNLOAD, BotCallbackText.UPLOAD_DOWNLOAD_DELETE)

    async def handle(self, ctx: CallbackContext) -> None:
        downloader = ctx.downloader
        query = ctx.query
        kb = ctx.kb
        try:
            if ctx.data == BotCallbackText.UPLOAD_DOWNLOAD:
                self.__toggle_upload_param(downloader, 'download_upload')
            elif ctx.data == BotCallbackText.UPLOAD_DOWNLOAD_DELETE:
                self.__toggle_upload_param(downloader, 'delete')
            downloader.gc.save_config(downloader.gc.config)
            await kb.toggle_upload_setting_button(global_config=downloader.gc.config)
        except Exception as e:
            await query.message.reply_text(_('Upload settings failed.\n(See the terminal for details)'))
            log.error(_('Upload settings failed due to "{error}"').format(error=e))

    @staticmethod
    def __toggle_upload_param(downloader, param):
        current = downloader.gc.get_nesting_config(
            default_nesting=downloader.gc.default_upload_nesting, param='upload', nesting_param=param)
        downloader.gc.config.get('upload', downloader.gc.default_upload_nesting)[param] = not current
        u_s = _('Disable') if current else _('Enabled')
        u_p = ''
        if param == 'delete':
            u_p = _(
                'For "restricted forwarding", uploading after download and "deleting uploaded local files" is {u_s}.').format(
                u_s=u_s
            )
        elif param == 'download_upload':
            u_p = _('For "restricted forwarding", upload after download is {u_s}.').format(u_s=u_s)
        console.log(u_p, style='#FF4689')
        log.info(u_p)
