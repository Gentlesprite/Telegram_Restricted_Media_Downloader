# coding=UTF-8
# Author:Gentlesprite
# Software:PyCharm
# File:add_command_mode_handler.py
from functools import partial

import pyrogram
from pyrogram.handlers import MessageHandler
from pyrogram.types.bots_and_keyboards import CallbackQuery

from trmd import log
from trmd.language import _


class AddCommandModeHandler:
    def add_command_mode_handler(
            self,
            chat_id,
            callback_query: CallbackQuery,
            command: str,
            enable: bool
    ):
        """添加或移除命令输入模式的handler,按chat_id隔离以避免多用户互相串扰。"""
        if enable:
            # 同一用户若已有输入模式,先清退其旧handler,避免堆积。
            old = self.command_handlers.pop(chat_id, None)
            if old:
                self.remove_handler(old, group=-1)
            self.pending_tasks[chat_id] = {'command': command, 'step': 0, 'data': {}}
            command_handler = MessageHandler(
                partial(self.handle_command_input, chat_id, callback_query, command),
                filters=self.auth_filter & pyrogram.filters.chat(chat_id) & pyrogram.filters.text & (  # noqa.
                    lambda client, m: isinstance(
                        m,
                        pyrogram.types.Message
                    ) and m.text and m.text.strip() and not m.text.startswith(self.COMMAND_PREFIX_BLACKLIST)
                )
            )
            self.command_handlers[chat_id] = command_handler
            self.add_handler(command_handler, group=-1)
            log.info(_('Command input mode enabled, chat_id:"{chat_id}", command:"{command}".').format(
                chat_id=chat_id,
                command=command
            ))
        else:
            old = self.command_handlers.pop(chat_id, None)
            if old:
                self.remove_handler(old, group=-1)
                log.info(_('Command input mode closed, handlers cleared.'))
            self.pending_tasks.pop(chat_id, None)
