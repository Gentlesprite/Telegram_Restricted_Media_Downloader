# coding=UTF-8
# Author:Gentlesprite
# Software:PyCharm
# Time:2025-02-25 01:26:00
# File:__init__.py
import pyrogram

from trmd.methods.client import ClientMethods


class TRMDClient(ClientMethods, pyrogram.Client):
    pass
