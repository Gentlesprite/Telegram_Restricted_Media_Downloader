# coding=UTF-8
# Author:Gentlesprite
# Software:PyCharm
# File:toggle_setting_button.py
import pyrogram
from pyrogram.errors.exceptions.bad_request_400 import MessageNotModified

from trmd import log
from trmd.language import _
from trmd.enums import (
    BotButton,
    BotCallbackText
)


class ToggleSettingButton:
    async def toggle_setting_button(
            self,
            global_config: dict,
            user_config: dict
    ) -> None:
        try:
            await self.callback_query.message.edit_text(
                rich_message=pyrogram.types.InputRichMessage(
                    blocks=[
                        pyrogram.types.InputRichBlockSectionHeading(
                            text=BotButton.SETTING,
                            size=2
                        ),
                        pyrogram.types.InputRichBlockButtons(buttons=[
                            pyrogram.types.RichMessageButton(
                                text=BotButton.CLOSE_NOTICE if global_config.get(
                                    BotCallbackText.NOTICE) else BotButton.OPEN_NOTICE,
                                callback_data=BotCallbackText.NOTICE
                            ),
                            pyrogram.types.RichMessageButton(
                                text=BotButton.EXPORT_TABLE_SETTING,
                                callback_data=BotCallbackText.EXPORT_TABLE
                            )
                        ]),
                        pyrogram.types.InputRichBlockButtons(buttons=[
                            pyrogram.types.RichMessageButton(
                                text=BotButton.CLOSE_EXIT_SHUTDOWN if user_config.get(
                                    'is_shutdown') else BotButton.OPEN_EXIT_SHUTDOWN,
                                callback_data=BotCallbackText.SHUTDOWN
                            ),
                            pyrogram.types.RichMessageButton(
                                text=BotButton.FORWARD_SETTING,
                                callback_data=BotCallbackText.FORWARD_SETTING
                            )
                        ]),
                        pyrogram.types.InputRichBlockButtons(buttons=[
                            pyrogram.types.RichMessageButton(
                                text=BotButton.DOWNLOAD_SETTING,
                                callback_data=BotCallbackText.DOWNLOAD_SETTING
                            ),
                            pyrogram.types.RichMessageButton(
                                text=BotButton.UPLOAD_SETTING,
                                callback_data=BotCallbackText.UPLOAD_SETTING
                            )
                        ]),
                        pyrogram.types.InputRichBlockButtons(buttons=[
                            pyrogram.types.RichMessageButton(
                                text=BotButton.HELP_PAGE,
                                callback_data=BotCallbackText.BACK_HELP
                            )
                        ])
                    ],
                    skip_entity_detection=True
                )
            )
        except MessageNotModified:
            pass
        except Exception as e:
            await self.callback_query.message.reply_text(
                _('Failed to switch button state.\n(See the terminal for details)'))
            log.error(_('Failed to switch button state due to "{error}"').format(error=e))
