# coding=UTF-8
# Author:Gentlesprite
# Software:PyCharm
# File:__init__.py
from .forward import Forward
from .forward_media_group import ForwardMediaGroup
from .get_forward_link_from_bot import GetForwardLinkFromBot
from .send_pay_qr import SendPayQr


class ForwardMethods(
    Forward,
    ForwardMediaGroup,
    GetForwardLinkFromBot,
    SendPayQr,
):
    pass
