# coding=UTF-8
# Author:Gentlesprite
# Software:PyCharm
# File:add_auth_mode_handler.py
from functools import partial

import pyrogram
from pyrogram.handlers import MessageHandler
from pyrogram.types.bots_and_keyboards import CallbackQuery

from trmd import log
from trmd.language import _


class AddAuthModeHandler:
    def add_auth_mode_handler(
            self,
            chat_id,
            callback_query: CallbackQuery,
            enable: bool
    ):
        """添加或移除"添加授权用户"输入模式的handler,按chat_id隔离以避免多用户互相串扰。"""
        if enable:
            # 同一用户若已有输入模式,先清退其旧handler,避免堆积。
            old = self.auth_handlers.pop(chat_id, None)
            if old:
                self.remove_handler(old, group=-1)
            auth_handler = MessageHandler(
                partial(self.handle_auth_input, chat_id, callback_query),
                filters=self.auth_filter & pyrogram.filters.chat(chat_id) & pyrogram.filters.text & (  # noqa.
                    lambda client, m: isinstance(
                        m,
                        pyrogram.types.Message
                    ) and m.text and m.text.strip() and not m.text.startswith('/')
                )
            )
            self.auth_handlers[chat_id] = auth_handler
            self.add_handler(auth_handler, group=-1)
            log.info(_('Added authorized user input mode enabled, chat_id:"{chat_id}".').format(chat_id=chat_id))
        else:
            old = self.auth_handlers.pop(chat_id, None)
            if old:
                self.remove_handler(old, group=-1)
                log.info(_('Add auth user input mode closed, handlers cleared.'))
