# coding=UTF-8
# Author:Gentlesprite
# Software:PyCharm
# File:calendar_keyboard.py
import calendar
import datetime

from typing import (
    Union,
    Optional
)

import pyrogram
from pyrogram.errors.exceptions.bad_request_400 import MessageNotModified

from trmd.language import _
from trmd.utils import (
    rich_text,
    attach_task,
    extract_message_text
)
from trmd.enums import (
    BotButton,
    BotCallbackText,
    CalenderKeyboard
)


class CalendarKeyboard:
    async def calendar_keyboard(
            self,
            dtype: Union[CalenderKeyboard, str],
            year: Optional[int] = datetime.datetime.now().year,
            month: Optional[int] = datetime.datetime.now().month,
            selected_date: Optional[str] = None,
            chat_id=None,
            text: Union[str, None] = None
    ):
        """渲染日期选择日历,text为提示正文时与日历合并编辑避免覆盖。"""
        keyboard: list = []
        prev_month: int = month - 1 if month > 1 else 12
        prev_year: int = year if month > 1 else year - 1
        next_month: int = month + 1 if month < 12 else 1
        next_year: int = year if month < 12 else year + 1
        if dtype == CalenderKeyboard.START_TIME_BUTTON:
            _dtype = 'start'
        elif dtype == CalenderKeyboard.END_TIME_BUTTON:
            _dtype = 'end'
        else:
            return None
        nav_row = [
            pyrogram.types.RichMessageButton('◀️', callback_data=f'time_dec_month_{_dtype}_{prev_year}_{prev_month}'),
            # 中间的「年-月」按钮可点击,用于打开年份选择键盘;打开时选中年份即日历当前年。
            pyrogram.types.RichMessageButton(
                f'{year}-{month:02d}',
                callback_data=f'select_year_{_dtype}_{year}_{month}_{year}'
            ),
            pyrogram.types.RichMessageButton('▶️', callback_data=f'time_inc_month_{_dtype}_{next_year}_{next_month}')
        ]
        keyboard.append(pyrogram.types.InputRichBlockButtons(buttons=nav_row))

        week_days = [_('Mon'), _('Tue'), _('Wed'), _('Thu'), _('Fri'), _('Sat'), _('Sun')]
        week_row = [pyrogram.types.RichMessageButton(day, callback_data=BotCallbackText.NULL) for day in week_days]
        keyboard.append(pyrogram.types.InputRichBlockButtons(buttons=week_row))

        cal = calendar.monthcalendar(year, month)
        # 已选日期与当前展示的年月一致时,用绿色按钮标记那一天。
        selected_day: Optional[int] = None
        if selected_date:
            selected_dt = datetime.datetime.strptime(selected_date, '%Y-%m-%d %H:%M:%S')
            if selected_dt.year == year and selected_dt.month == month:
                selected_day = selected_dt.day
        for week in cal:
            row = []
            for day in week:
                if day == 0:
                    row.append(pyrogram.types.RichMessageButton(' ', callback_data=BotCallbackText.NULL))
                else:
                    date_str = f'{year}-{month:02d}-{day:02d} 00:00:00'
                    day_style = pyrogram.enums.ButtonStyle.SUCCESS if day == selected_day else pyrogram.enums.ButtonStyle.DEFAULT
                    row.append(pyrogram.types.RichMessageButton(
                        text=str(day),
                        callback_data=f'set_specific_time_{_dtype}_{date_str}',
                        style=day_style
                    ))
            keyboard.append(pyrogram.types.InputRichBlockButtons(buttons=row))

        keyboard.append(
            pyrogram.types.InputRichBlockButtons(buttons=[
                pyrogram.types.RichMessageButton(
                    text=BotButton.CONFIRM_AND_RETURN,
                    callback_data=BotCallbackText.DOWNLOAD_CHAT_DATE_FILTER,
                    style=pyrogram.enums.ButtonStyle.SUCCESS
                ),
                pyrogram.types.RichMessageButton(
                    text=BotButton.CANCEL_AND_RETURN,
                    callback_data=f'{BotCallbackText.CANCEL_AND_RETURN}_{_dtype}',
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
                            text=rich_text(
                                text if text is not None
                                else extract_message_text(self.callback_query.message)
                            )
                        ),
                        *keyboard
                    ],
                    skip_entity_detection=True
                )
            )
        except MessageNotModified:
            pass
