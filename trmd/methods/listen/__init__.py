# coding=UTF-8
# Author:Gentlesprite
# Software:PyCharm
# File:__init__.py
from .cancel_listen import CancelListen
from .cancel_listen_from_web import CancelListenFromWeb
from .on_listen import OnListen
from .listen_download import ListenDownload
from .check_type import CheckType
from .listen_forward import ListenForward
from .handle_forwarded_media import HandleForwardedMedia


class ListenMethods(
    CancelListen,
    CancelListenFromWeb,
    OnListen,
    ListenDownload,
    CheckType,
    ListenForward,
    HandleForwardedMedia,
):
    pass
