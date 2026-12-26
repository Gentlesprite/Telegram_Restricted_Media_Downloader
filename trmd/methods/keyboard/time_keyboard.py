# coding=UTF-8
# Author:Gentlesprite
# Software:PyCharm
# File:time_keyboard.py
import datetime

from typing import (
    Union,
    Optional
)

import pyrogram

from trmd.language import _
from trmd.enums import (
    BotButton,
    BotCallbackText,
    CalenderKeyboard
)


class TimeKeyboard:
    @staticmethod
    def time_keyboard(
            dtype: Union[CalenderKeyboard, str],
            date: str,
            adjust_step: Optional[int] = 1
    ):
        dt = datetime.datetime.strptime(date, '%Y-%m-%d %H:%M:%S')
        _dtype = dtype if isinstance(dtype, str) else 'start' if dtype == CalenderKeyboard.START_TIME_BUTTON else 'end'
        hour, minute, second = 'hour', 'minute', 'second'

        def _get_updated_time(field: str, delta: int) -> str:
            new_dt = dt.replace(
                hour=(dt.hour + delta) % 24 if field == hour else dt.hour,
                minute=(dt.minute + delta) % 60 if field == minute else dt.minute,
                second=(dt.second + delta) % 60 if field == second else dt.second
            )
            return new_dt.strftime('%Y-%m-%d %H:%M:%S')

        time_keyboard = [
            pyrogram.types.InputRichBlockButtons(buttons=[
                pyrogram.types.RichMessageButton(
                    text=_('Step value: {adjust_step}').format(adjust_step=adjust_step),
                    callback_data=f'adjust_step_{dtype}_{adjust_step}'
                )
            ]),
            pyrogram.types.InputRichBlockButtons(buttons=[
                pyrogram.types.RichMessageButton(
                    text='◀️',
                    callback_data=f'set_time_{_dtype}_{_get_updated_time(hour, -adjust_step)}'
                ),
                pyrogram.types.RichMessageButton(
                    text=_('Hour'), callback_data=BotCallbackText.NULL
                ),
                pyrogram.types.RichMessageButton(
                    text='▶️',
                    callback_data=f'set_time_{_dtype}_{_get_updated_time(hour, adjust_step)}'
                )
            ]),
            pyrogram.types.InputRichBlockButtons(buttons=[
                pyrogram.types.RichMessageButton(
                    text='◀️',
                    callback_data=f'set_time_{_dtype}_{_get_updated_time(minute, -adjust_step)}'
                ),
                pyrogram.types.RichMessageButton(
                    text=_('Minute'), callback_data=BotCallbackText.NULL
                ),
                pyrogram.types.RichMessageButton(
                    text='▶️',
                    callback_data=f'set_time_{_dtype}_{_get_updated_time(minute, adjust_step)}'
                )
            ]),
            pyrogram.types.InputRichBlockButtons(buttons=[
                pyrogram.types.RichMessageButton(
                    text='◀️',
                    callback_data=f'set_time_{_dtype}_{_get_updated_time(second, -adjust_step)}'
                ),
                pyrogram.types.RichMessageButton(
                    text=_('Second'), callback_data=BotCallbackText.NULL
                ),
                pyrogram.types.RichMessageButton(
                    text='▶️',
                    callback_data=f'set_time_{_dtype}_{_get_updated_time(second, adjust_step)}'
                )
            ]),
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
        ]

        return time_keyboard
