# coding=UTF-8
# Author:Gentlesprite
# Software:PyCharm
# File:__init__.py
from .rebuild_loop_bound_state import RebuildLoopBoundState
from .authorize import Authorize
from .authorize_web import AuthorizeWeb
from .get_chat_history import GetChatHistory
from .get_session import GetSession
from .get_file import GetFile
from .stream_media import StreamMedia


class ClientMethods(
    RebuildLoopBoundState,
    Authorize,
    AuthorizeWeb,
    GetChatHistory,
    GetSession,
    GetFile,
    StreamMedia,
):
    pass
