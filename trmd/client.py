# coding=UTF-8
# Author:Gentlesprite
# Software:PyCharm
# Time:2025-02-25 01:26:00
# File:client.py
import pyrogram

from trmd.session import TRMDSession  # noqa.
from trmd.methods.client import ClientMethods
from trmd.methods.client.get_chunk import get_chunk  # noqa.


class TRMDClient(ClientMethods, pyrogram.Client):
    pass
