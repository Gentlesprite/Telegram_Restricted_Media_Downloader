# coding=UTF-8
# Author:Gentlesprite
# Software:PyCharm
# File:command_button.py
from trmd.handlers.callback_context import CallbackContext
from trmd.handlers.callback_handler import CallbackHandler
from trmd.enums import (
    BotCallbackText,
    BotCommandText
)


class CommandButtonHandler(CallbackHandler):
    exact = (
        BotCallbackText.COMMAND_DOWNLOAD,
        BotCallbackText.COMMAND_UPLOAD,
        BotCallbackText.COMMAND_UPLOAD_R,
        BotCallbackText.COMMAND_DOWNLOAD_CHAT,
        BotCallbackText.COMMAND_FORWARD,
        BotCallbackText.LISTEN_DOWNLOAD_BTN,
        BotCallbackText.LISTEN_FORWARD_BTN
    )

    async def handle(self, ctx: CallbackContext) -> None:
        downloader = ctx.downloader
        query = ctx.query
        data = ctx.data
        command_map = {
            BotCallbackText.COMMAND_DOWNLOAD: BotCommandText.DOWNLOAD[0],
            BotCallbackText.COMMAND_DOWNLOAD_CHAT: BotCommandText.DOWNLOAD_CHAT[0],
            BotCallbackText.COMMAND_UPLOAD: BotCommandText.UPLOAD[0],
            BotCallbackText.COMMAND_UPLOAD_R: BotCommandText.UPLOAD_R[0],
            BotCallbackText.COMMAND_FORWARD: BotCommandText.FORWARD[0],
            BotCallbackText.LISTEN_DOWNLOAD_BTN: BotCommandText.LISTEN_DOWNLOAD[0],
            BotCallbackText.LISTEN_FORWARD_BTN: BotCommandText.LISTEN_FORWARD[0]
        }
        command = command_map.get(data)
        if not command:
            return None
        # 复用start_command_guide,与直接发送无参命令进入引导的行为保持一致。
        await downloader.start_command_guide(message=query.message, command=command, callback_query=query)
