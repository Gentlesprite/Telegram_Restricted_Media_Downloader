# coding=UTF-8
# Author:Gentlesprite
# Software:PyCharm
# File:month_keyboard.py
from typing import Union

import pyrogram
from pyrogram.errors.exceptions.bad_request_400 import MessageNotModified

from trmd.utils import (
    rich_text,
    attach_task,
    extract_message_text
)
from trmd.enums import (
    BotButton,
    BotCallbackText,
    BotCallbackPrefix,
    CalenderKeyboard
)


class MonthKeyboard:
    async def month_keyboard(
            self,
            dtype: Union[CalenderKeyboard, str],
            year: int,
            month: int,
            chat_id=None
    ):
        # 月份键盘以4列展示一年12个月,点击月份即回到该年该月的日历。
        keyboard: list = []
        if dtype == CalenderKeyboard.START_TIME_BUTTON:
            _dtype = 'start'
        elif dtype == CalenderKeyboard.END_TIME_BUTTON:
            _dtype = 'end'
        else:
            return None
        # 顶部年份按钮可点击,点击后回到年份选择面板,方便选错年份时重选。
        keyboard.append(pyrogram.types.InputRichBlockButtons(buttons=[
            pyrogram.types.RichMessageButton(
                str(year),
                callback_data=f'{BotCallbackPrefix.SELECT_YEAR}{_dtype}_{year}_{month}_{year}'
            )
        ]))
        for row_start in range(1, 13, 4):
            row = []
            for _month in range(row_start, row_start + 4):
                # 当前月份用绿色按钮标记,与其余月份区分。
                month_style = pyrogram.enums.ButtonStyle.SUCCESS if _month == month else pyrogram.enums.ButtonStyle.DEFAULT
                row.append(pyrogram.types.RichMessageButton(
                    text=f'{_month:02d}',
                    callback_data=f'{BotCallbackPrefix.SET_MONTH}{_dtype}_{year}_{_month}',
                    style=month_style
                ))
            keyboard.append(pyrogram.types.InputRichBlockButtons(buttons=row))
        keyboard.append(
            pyrogram.types.InputRichBlockButtons(buttons=[
                pyrogram.types.RichMessageButton(
                    text=BotButton.RETURN,
                    # 返回回到年份选择,并沿用当前选中的年份与月份。
                    callback_data=f'{BotCallbackPrefix.SELECT_YEAR}{_dtype}_{year}_{month}_{year}'
                ),
                pyrogram.types.RichMessageButton(
                    text=BotButton.CANCEL_TASK,
                    callback_data=BotCallbackText.DOWNLOAD_CHAT_ID_CANCEL,
                    style=pyrogram.enums.ButtonStyle.DANGER
                )
            ])
        )
        # 传入chat_id时才挂载任务身份,避免影响其他复用此日历的场合。
        if chat_id is not None:
            keyboard = attach_task(keyboard, chat_id)
        try:
            await self.callback_query.message.edit_text(
                rich_message=pyrogram.types.InputRichMessage(
                    blocks=[
                        pyrogram.types.InputRichBlockParagraph(
                            text=rich_text(extract_message_text(self.callback_query.message))
                        ),
                        *keyboard
                    ],
                    skip_entity_detection=True
                )
            )
        except MessageNotModified:
            pass
