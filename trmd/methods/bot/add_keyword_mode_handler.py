# coding=UTF-8
# Author:Gentlesprite
# Software:PyCharm
# File:add_keyword_mode_handler.py
from functools import partial
from typing import Callable

import pyrogram
from pyrogram.handlers import MessageHandler
from pyrogram.types.bots_and_keyboards import CallbackQuery

from trmd import log
from trmd.language import _


class AddKeywordModeHandler:
    def add_keyword_mode_handler(
            self,
            chat_id,
            callback_query: CallbackQuery,
            callback_prompt: Callable,
            enable: bool,
            task_chat_id=None
    ):
        """添加或移除关键词输入模式的handler。

        chat_id为接收文本输入的会话(用户),以它为key保证同一用户同时只有一个输入模式;
        task_chat_id为该输入模式绑定的下载任务(频道),使同一用户的多个任务各写各的配置。
        字典值为(任务频道id, handler),便于切换输入模式时判断上一个归属的任务。
        """
        if task_chat_id is None:
            task_chat_id = chat_id
        if enable:
            # 同一用户若已有输入模式,先清退其旧handler,避免堆积。
            old = self.keyword_handlers.pop(chat_id, None)
            if old:
                self.remove_handler(old[1], group=-1)
            keyword_handler = MessageHandler(
                partial(self.handle_keyword_input, task_chat_id, callback_query, callback_prompt),
                filters=self.auth_filter & pyrogram.filters.chat(chat_id) & pyrogram.filters.text & (  # noqa.
                    lambda client, m: isinstance(
                        m,
                        pyrogram.types.Message
                    ) and m.text and m.text.strip() and not m.text.startswith(
                        '/') and not m.text.startswith('http')
                )
            )
            self.keyword_handlers[chat_id] = (task_chat_id, keyword_handler)
            self.add_handler(keyword_handler, group=-1)
            log.info(_('User input mode enabled, chat_id:"{chat_id}", task_chat_id:"{task_chat_id}".').format(
                chat_id=chat_id,
                task_chat_id=task_chat_id
            ))
        else:
            old = self.keyword_handlers.pop(chat_id, None)
            if old:
                self.remove_handler(old[1], group=-1)
                log.info(_('Input mode closed, handlers cleared.'))
