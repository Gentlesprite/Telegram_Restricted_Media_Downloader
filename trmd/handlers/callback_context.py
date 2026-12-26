# coding=UTF-8
# Author:Gentlesprite
# Software:PyCharm
# File:callback_context.py
from dataclasses import dataclass

import pyrogram
from pyrogram.types.bots_and_keyboards import CallbackQuery

from trmd.methods.keyboard import KeyboardMethods


@dataclass
class CallbackContext:
    """回调处理上下文,聚合handler需要访问的对象,避免闭包捕获。"""
    downloader: 'TRMDDownloader'  # noqa.
    client: pyrogram.Client
    query: CallbackQuery
    kb: KeyboardMethods
    data: str
