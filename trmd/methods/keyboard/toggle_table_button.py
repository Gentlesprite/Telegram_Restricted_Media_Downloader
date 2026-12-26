# coding=UTF-8
# Author:Gentlesprite
# Software:PyCharm
# File:toggle_table_button.py
from typing import Union

import pyrogram
from pyrogram.errors.exceptions.bad_request_400 import MessageNotModified

from trmd import log
from trmd.language import _
from trmd.enums import (
    BotButton,
    BotCallbackText
)


class ToggleTableButton:
    async def toggle_table_button(
            self,
            config: dict,
            choice: Union[str, None] = None
    ) -> None:
        try:
            await self.callback_query.message.edit_text(
                rich_message=pyrogram.types.InputRichMessage(
                    blocks=[
                        pyrogram.types.InputRichBlockSectionHeading(
                            text=BotButton.EXPORT_TABLE_SETTING,
                            size=2
                        ),
                        pyrogram.types.InputRichBlockButtons(buttons=[
                            pyrogram.types.RichMessageButton(
                                text=BotButton.CLOSE_LINK_TABLE if config.get(
                                    'export_table').get('link') else BotButton.OPEN_LINK_TABLE,
                                callback_data=BotCallbackText.TOGGLE_LINK_TABLE
                            ),
                            pyrogram.types.RichMessageButton(
                                text=BotButton.CLOSE_COUNT_TABLE if config.get(
                                    'export_table').get('count') else BotButton.OPEN_COUNT_TABLE,
                                callback_data=BotCallbackText.TOGGLE_COUNT_TABLE
                            )
                        ]),
                        pyrogram.types.InputRichBlockButtons(buttons=[
                            pyrogram.types.RichMessageButton(
                                text=BotButton.CLOSE_UPLOAD_TABLE if config.get(
                                    'export_table').get('upload') else BotButton.OPEN_UPLOAD_TABLE,
                                callback_data=BotCallbackText.TOGGLE_UPLOAD_TABLE
                            )
                        ]),
                        pyrogram.types.InputRichBlockButtons(buttons=[
                            pyrogram.types.RichMessageButton(
                                text=BotButton.RETURN,
                                callback_data=BotCallbackText.SETTING
                            )
                        ])
                    ],
                    skip_entity_detection=True
                )
            )
        except MessageNotModified:
            pass
        except Exception as _e:
            if choice:
                if choice == 'link':
                    prompt: str = _('Link')
                elif choice == 'count':
                    prompt: str = _('Count')
                elif choice == 'upload':
                    prompt: str = _('Upload')
                else:
                    prompt: str = ''
                await self.callback_query.message.reply_text(
                    _('Failed to enable or disable exporting {prompt} statistics table\n(see the terminal for details)').format(
                        prompt=prompt
                    )
                )
                log.error(
                    _('Failed to enable or disable exporting {prompt} statistics table due to "{error}"').format(
                        prompt=prompt,
                        error=_e
                    ))
            else:
                log.error(_('Failed to enable or disable exporting the statistics table due to "{error}"').format(
                    error=_e
                ))
