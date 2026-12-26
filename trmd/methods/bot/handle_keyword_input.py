# coding=UTF-8
# Author:Gentlesprite
# Software:PyCharm
# File:handle_keyword_input.py
from typing import (
    Union,
    Callable
)

import pyrogram
from pyrogram.errors.exceptions.bad_request_400 import MessageNotModified
from pyrogram.types.bots_and_keyboards import CallbackQuery

from trmd.language import _
from trmd.utils import (
    rich_text,
    attach_task
)
from trmd.enums import (
    BotButton,
    BotCallbackText
)
from trmd.methods.keyboard.keyword_filter_button import KeywordFilterButton


class HandleKeywordInput:
    async def handle_keyword_input(
            self,
            chat_id: Union[str, int],
            callback_query: CallbackQuery,
            callback_prompt: Callable,
            _client: pyrogram.Client,
            message: pyrogram.types.Message
    ) -> None:
        """处理用户输入的关键词。chat_id为输入模式绑定的下载任务(频道)id。"""

        text: str = message.text.strip()

        if not text:
            return None
        # 该任务若已执行或取消(配置已移除),则忽略输入,避免写回已失效的配置。
        if chat_id not in self.download_chat_filter:
            return None

        # 以空格分隔关键词。
        keywords = [kw.strip() for kw in text.split() if kw.strip()]
        for keyword in keywords:
            if keyword in self.adding_keywords.get(chat_id, []):
                # 回调数据只携带关键词在列表中的下标,避免超长关键词把callback_data撑破64字节限制。
                keyword_index: int = self.adding_keywords[chat_id].index(keyword)
                try:
                    await callback_query.message.edit_text(
                        rich_message=pyrogram.types.InputRichMessage(
                            blocks=[
                                pyrogram.types.InputRichBlockParagraph(
                                    text=rich_text(
                                        _('🚛`{keyword}` has been added. Choose how to handle it to continue.').format(
                                            keyword=keyword
                                        )
                                    )
                                ),
                                *attach_task([
                                    pyrogram.types.InputRichBlockButtons(buttons=[
                                        pyrogram.types.RichMessageButton(
                                            text=BotButton.DROP,
                                            callback_data=f'{BotCallbackText.DROP_KEYWORD}_{keyword_index}'
                                        ),
                                        pyrogram.types.RichMessageButton(
                                            text=BotButton.IGNORE,
                                            callback_data=f'{BotCallbackText.IGNORE_KEYWORD}_{keyword_index}'
                                        )
                                    ])
                                ], chat_id)
                            ],
                            skip_entity_detection=True
                        )
                    )
                    return None
                except MessageNotModified:
                    pass
            else:
                self.download_chat_filter[chat_id]['keyword'].keyword[keyword] = True
                self.adding_keywords.setdefault(chat_id, []).append(keyword)  # 添加到正在添加的关键词列表。
                try:
                    await callback_query.message.edit_text(
                        rich_message=pyrogram.types.InputRichMessage(
                            blocks=[
                                pyrogram.types.InputRichBlockParagraph(
                                    text=rich_text(callback_prompt())
                                ),
                                *attach_task(
                                    KeywordFilterButton.keyword_filter_button(
                                        self.adding_keywords.get(chat_id, []),
                                        match_caption=self.download_chat_filter[chat_id]['keyword'].match_caption,
                                        match_file_name=self.download_chat_filter[chat_id]['keyword'].match_file_name,
                                        case_sensitive=self.download_chat_filter[chat_id]['keyword'].case_sensitive
                                    ),
                                    chat_id
                                )
                            ],
                            skip_entity_detection=True
                        )
                    )
                except MessageNotModified:
                    pass
