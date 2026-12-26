# coding=UTF-8
# Author:Gentlesprite
# Software:PyCharm
# File:require_root.py
from pyrogram.types.bots_and_keyboards import CallbackQuery
from pyrogram.errors.exceptions.bad_request_400 import MessageNotModified

from trmd.language import _


class RequireRoot:
    @staticmethod
    async def require_root(
            downloader: 'TRMDDownloader',  # noqa.
            query: CallbackQuery
    ) -> bool:
        """非root时编辑当前消息给出提示并返回True,避免二次answer导致提示失效。"""
        if downloader.root and query.from_user.id == downloader.root[0]:
            return False
        try:
            await query.message.edit_text(_('⛔This action is only available to 「root」.'))
        except MessageNotModified:
            pass
        return True
