# coding=UTF-8
# Author:Gentlesprite
# Software:PyCharm
# File:year_keyboard.py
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


class YearKeyboard:
    async def year_keyboard(
            self,
            dtype: Union[CalenderKeyboard, str],
            year: int,
            month: int,
            selected_year: int,
            chat_id=None
    ):
        # 年份键盘以year为中心展示12个年份(前6年、后5年),◀️▶️按12年整页翻动;
        # selected_year为当前选中的年份,翻页只改变展示窗口,不改变选中年份。
        keyboard: list = []
        start_year: int = year - 6
        end_year: int = start_year + 11
        if dtype == CalenderKeyboard.START_TIME_BUTTON:
            _dtype = 'start'
        elif dtype == CalenderKeyboard.END_TIME_BUTTON:
            _dtype = 'end'
        else:
            return None
        nav_row = [
            pyrogram.types.RichMessageButton(
                '◀️',
                callback_data=f'select_year_{_dtype}_{year - 12}_{month}_{selected_year}'),
            pyrogram.types.RichMessageButton(f'{start_year}~{end_year}', callback_data=BotCallbackText.NULL),
            pyrogram.types.RichMessageButton(
                '▶️',
                callback_data=f'select_year_{_dtype}_{year + 12}_{month}_{selected_year}')
        ]
        keyboard.append(pyrogram.types.InputRichBlockButtons(buttons=nav_row))
        for row_start in range(start_year, end_year + 1, 4):
            row = []
            for _year in range(row_start, row_start + 4):
                # 选中的年份用绿色按钮标记,与其余年份区分。
                year_style = pyrogram.enums.ButtonStyle.SUCCESS if _year == selected_year else pyrogram.enums.ButtonStyle.DEFAULT
                row.append(pyrogram.types.RichMessageButton(
                    text=str(_year),
                    callback_data=f'{BotCallbackPrefix.SELECT_MONTH}{_dtype}_{_year}_{month}',
                    style=year_style
                ))
            keyboard.append(pyrogram.types.InputRichBlockButtons(buttons=row))
        keyboard.append(
            pyrogram.types.InputRichBlockButtons(buttons=[
                pyrogram.types.RichMessageButton(
                    text=BotButton.RETURN,
                    # 返回始终回到选中的年份,翻页不会改变它。
                    callback_data=f'set_year_{_dtype}_{selected_year}_{month}'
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
