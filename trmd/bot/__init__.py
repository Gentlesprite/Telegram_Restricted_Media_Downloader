# coding=UTF-8
# Author:Gentlesprite
# Software:PyCharm
# File:__init__.py
from trmd.methods.bot import BotMethods
from trmd.methods.keyboard import KeyboardMethods


class Bot(BotMethods):
    pass


class KeyboardButton(KeyboardMethods):
    pass


__all__ = [
    'Bot',
    'KeyboardButton',
]
