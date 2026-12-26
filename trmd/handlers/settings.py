# coding=UTF-8
# Author:Gentlesprite
# Software:PyCharm
# File:settings.py
from trmd.handlers.callback_context import CallbackContext
from trmd.handlers.callback_handler import CallbackHandler
from trmd.enums import BotCallbackText


class SettingsHandler(CallbackHandler):
    exact = (
        BotCallbackText.SETTING,
        BotCallbackText.EXPORT_TABLE,
        BotCallbackText.DOWNLOAD_SETTING,
        BotCallbackText.UPLOAD_SETTING,
        BotCallbackText.FORWARD_SETTING
    )

    async def handle(self, ctx: CallbackContext) -> None:
        downloader = ctx.downloader
        kb = ctx.kb
        if ctx.data == BotCallbackText.SETTING:
            await kb.toggle_setting_button(global_config=downloader.gc.config,
                                           user_config=downloader.user_config.config)
        elif ctx.data == BotCallbackText.EXPORT_TABLE:
            await kb.toggle_table_button(config=downloader.gc.config)
        elif ctx.data == BotCallbackText.DOWNLOAD_SETTING:
            await kb.toggle_download_setting_button(user_config=downloader.user_config.config)
        elif ctx.data == BotCallbackText.UPLOAD_SETTING:
            await kb.toggle_upload_setting_button(global_config=downloader.gc.config)
        elif ctx.data == BotCallbackText.FORWARD_SETTING:
            await kb.toggle_forward_setting_button(global_config=downloader.gc.config)
