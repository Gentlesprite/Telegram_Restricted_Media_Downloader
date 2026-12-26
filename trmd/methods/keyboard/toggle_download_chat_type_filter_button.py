# coding=UTF-8
# Author:Gentlesprite
# Software:PyCharm
# File:toggle_download_chat_type_filter_button.py
import pyrogram

from trmd.enums import (
    BotButton,
    BotCallbackText,
    DownloadType
)


class ToggleDownloadChatTypeFilterButton:
    @staticmethod
    def toggle_download_chat_type_filter_button(
            filter_config: dict
    ):
        return [
            pyrogram.types.InputRichBlockButtons(buttons=[
                pyrogram.types.RichMessageButton(
                    text=BotButton.VIDEO_ON if
                    getattr(filter_config['download_type'], DownloadType.VIDEO) else BotButton.VIDEO_OFF,
                    callback_data=BotCallbackText.TOGGLE_DOWNLOAD_CHAT_DTYPE_VIDEO
                ),
                pyrogram.types.RichMessageButton(
                    text=BotButton.PHOTO_ON if
                    getattr(filter_config['download_type'], DownloadType.PHOTO) else BotButton.PHOTO_OFF,
                    callback_data=BotCallbackText.TOGGLE_DOWNLOAD_CHAT_DTYPE_PHOTO
                )
            ]),
            pyrogram.types.InputRichBlockButtons(buttons=[
                pyrogram.types.RichMessageButton(
                    text=BotButton.AUDIO_ON if
                    getattr(filter_config['download_type'], DownloadType.AUDIO) else BotButton.AUDIO_OFF,
                    callback_data=BotCallbackText.TOGGLE_DOWNLOAD_CHAT_DTYPE_AUDIO
                ),
                pyrogram.types.RichMessageButton(
                    text=BotButton.VOICE_ON if
                    getattr(filter_config['download_type'], DownloadType.VOICE) else BotButton.VOICE_OFF,
                    callback_data=BotCallbackText.TOGGLE_DOWNLOAD_CHAT_DTYPE_VOICE
                )
            ]),
            pyrogram.types.InputRichBlockButtons(buttons=[
                pyrogram.types.RichMessageButton(
                    text=BotButton.ANIMATION_ON if
                    getattr(filter_config['download_type'], DownloadType.ANIMATION) else BotButton.ANIMATION_OFF,
                    callback_data=BotCallbackText.TOGGLE_DOWNLOAD_CHAT_DTYPE_ANIMATION
                ),
                pyrogram.types.RichMessageButton(
                    text=BotButton.DOCUMENT_ON if
                    getattr(filter_config['download_type'], DownloadType.DOCUMENT) else BotButton.DOCUMENT_OFF,
                    callback_data=BotCallbackText.TOGGLE_DOWNLOAD_CHAT_DTYPE_DOCUMENT
                )
            ]),
            pyrogram.types.InputRichBlockButtons(buttons=[
                pyrogram.types.RichMessageButton(
                    text=BotButton.VIDEO_NOTE_ON if
                    getattr(filter_config['download_type'], DownloadType.VIDEO_NOTE) else BotButton.VIDEO_NOTE_OFF,
                    callback_data=BotCallbackText.TOGGLE_DOWNLOAD_CHAT_DTYPE_VIDEO_NOTE
                ),
                pyrogram.types.RichMessageButton(
                    text=BotButton.LIVE_PHOTO_ON if
                    getattr(filter_config['download_type'], DownloadType.LIVE_PHOTO) else BotButton.LIVE_PHOTO_OFF,
                    callback_data=BotCallbackText.TOGGLE_DOWNLOAD_CHAT_DTYPE_LIVE_PHOTO
                )
            ]),
            pyrogram.types.InputRichBlockButtons(buttons=[
                pyrogram.types.RichMessageButton(
                    text=BotButton.RETURN,
                    callback_data=BotCallbackText.DOWNLOAD_CHAT_FILTER
                )
            ])
        ]
