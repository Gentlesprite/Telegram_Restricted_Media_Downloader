# coding=UTF-8
# Author:Gentlesprite
# Software:PyCharm
# File:callback_data.py
from typing import Union

import pyrogram
from pyrogram.errors.exceptions.bad_request_400 import QueryIdInvalid
from pyrogram.types.bots_and_keyboards import CallbackQuery

from trmd import log
from trmd.language import _


class CallbackDataMethod:
    @staticmethod
    async def callback_data(client: pyrogram.Client, callback_query: CallbackQuery) -> Union[str, None]:
        try:
            await callback_query.answer()
        except QueryIdInvalid as e:  # 弱网下answer回调可能超过Telegram的query_id有效期(约数秒)而失效。
            log.info(_('Callback answer timed out, query_id expired, skipped this answer due to "{error}"').format(
                error=e
            ))
        data = callback_query.data
        if not data:
            return None
        if isinstance(data, str):
            return data
