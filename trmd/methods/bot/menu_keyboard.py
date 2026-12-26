# coding=UTF-8
# Author:Gentlesprite
# Software:PyCharm
# File:menu_keyboard.py
import pyrogram

from trmd.remote import rc
from trmd.enums import (
    BotButton,
    BotCallbackText
)


class MenuKeyboard:
    @staticmethod
    def menu_keyboard(level: str = 'main', is_root: bool = False) -> list:
        """按层级返回富文本按钮块:main为分组主菜单,download/listen/upload/auth为二级子菜单。"""
        config: dict = rc.cached_config()
        if level == 'download':
            button_rows = [
                [
                    pyrogram.types.RichMessageButton(
                        text=BotButton.CMD_DOWNLOAD,
                        callback_data=BotCallbackText.COMMAND_DOWNLOAD
                    ),
                    pyrogram.types.RichMessageButton(
                        text=BotButton.CMD_DOWNLOAD_CHAT,
                        callback_data=BotCallbackText.COMMAND_DOWNLOAD_CHAT
                    )
                ],
                [
                    pyrogram.types.RichMessageButton(
                        text=BotButton.HELP_PAGE,
                        callback_data=BotCallbackText.MENU_BACK
                    )
                ]
            ]
        elif level == 'listen':
            button_rows = [
                [
                    pyrogram.types.RichMessageButton(
                        text=BotButton.LISTEN_DOWNLOAD_BTN,
                        callback_data=BotCallbackText.LISTEN_DOWNLOAD_BTN
                    ),
                    pyrogram.types.RichMessageButton(
                        text=BotButton.LISTEN_FORWARD_BTN,
                        callback_data=BotCallbackText.LISTEN_FORWARD_BTN
                    )
                ],
                [
                    pyrogram.types.RichMessageButton(
                        text=BotButton.LOOKUP_LISTEN_INFO,
                        callback_data=BotCallbackText.LOOKUP_LISTEN_INFO
                    )
                ],
                [
                    pyrogram.types.RichMessageButton(
                        text=BotButton.HELP_PAGE,
                        callback_data=BotCallbackText.MENU_BACK
                    )
                ]
            ]
        elif level == 'upload':
            button_rows = [
                [
                    pyrogram.types.RichMessageButton(
                        text=BotButton.CMD_UPLOAD,
                        callback_data=BotCallbackText.COMMAND_UPLOAD
                    ),
                    pyrogram.types.RichMessageButton(
                        text=BotButton.CMD_UPLOAD_R,
                        callback_data=BotCallbackText.COMMAND_UPLOAD_R
                    )
                ],
                [
                    pyrogram.types.RichMessageButton(
                        text=BotButton.HELP_PAGE,
                        callback_data=BotCallbackText.MENU_BACK
                    )
                ]
            ]
        elif level == 'auth':
            button_rows = [
                [
                    pyrogram.types.RichMessageButton(
                        text=BotButton.AUTH,
                        callback_data=BotCallbackText.AUTH
                    ),
                    pyrogram.types.RichMessageButton(
                        text=BotButton.LOOKUP_AUTH_INFO,
                        callback_data=BotCallbackText.LOOKUP_AUTH_INFO
                    )
                ],
                [
                    pyrogram.types.RichMessageButton(
                        text=BotButton.HELP_PAGE,
                        callback_data=BotCallbackText.MENU_BACK
                    )
                ]
            ]
        else:
            feature_rows = [
                [
                    pyrogram.types.RichMessageButton(
                        text=BotButton.MENU_DOWNLOAD,
                        callback_data=BotCallbackText.MENU_DOWNLOAD,
                        style=pyrogram.enums.ButtonStyle.PRIMARY
                    ),
                    pyrogram.types.RichMessageButton(
                        text=BotButton.MENU_UPLOAD,
                        callback_data=BotCallbackText.MENU_UPLOAD,
                        style=pyrogram.enums.ButtonStyle.PRIMARY
                    )
                ],
                [
                    pyrogram.types.RichMessageButton(
                        text=BotButton.CMD_FORWARD,
                        callback_data=BotCallbackText.COMMAND_FORWARD,
                        style=pyrogram.enums.ButtonStyle.PRIMARY
                    ),
                    pyrogram.types.RichMessageButton(
                        text=BotButton.MENU_LISTEN,
                        callback_data=BotCallbackText.MENU_LISTEN,
                        style=pyrogram.enums.ButtonStyle.PRIMARY
                    )
                ]
            ]
            auth_row = [
                [
                    pyrogram.types.RichMessageButton(
                        text=BotButton.AUTH_MENU,
                        callback_data=BotCallbackText.MENU_AUTH,
                        style=pyrogram.enums.ButtonStyle.PRIMARY
                    )
                ]
            ] if is_root else []
            proxy_seller_url: str = rc.proxy_seller_url
            proxy_seller_row: list = [[
                pyrogram.types.RichMessageButton(
                    text=BotButton.PROXY_SELLER,
                    url=proxy_seller_url,
                    style=pyrogram.enums.ButtonStyle.DANGER
                )
            ]] if proxy_seller_url else []
            button_rows = feature_rows + auth_row + [
                [
                    pyrogram.types.RichMessageButton(
                        text=BotButton.GITHUB,
                        url=config.get('github', rc.DEFAULT_GITHUB) + '/releases'
                    ),
                    pyrogram.types.RichMessageButton(
                        text=BotButton.SUBSCRIBE_CHANNEL,
                        url=config.get('subscribe_channel', rc.DEFAULT_SUBSCRIBE_CHANNEL)
                    )
                ],
                [
                    pyrogram.types.RichMessageButton(
                        text=BotButton.VIDEO_TUTORIAL,
                        url=config.get('video_tutorial', rc.DEFAULT_VIDEO_TUTORIAL)
                    ),
                    pyrogram.types.RichMessageButton(
                        text=BotButton.PAY,
                        callback_data=BotCallbackText.PAY,
                        style=pyrogram.enums.ButtonStyle.SUCCESS
                    )
                ],
                *proxy_seller_row,
                [
                    pyrogram.types.RichMessageButton(
                        text=BotButton.SETTING,
                        callback_data=BotCallbackText.SETTING,
                        style=pyrogram.enums.ButtonStyle.PRIMARY
                    )
                ]
            ]
        return [
            pyrogram.types.InputRichBlockButtons(buttons=row) for row in button_rows
        ]
