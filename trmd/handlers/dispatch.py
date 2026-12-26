# coding=UTF-8
# Author:Gentlesprite
# Software:PyCharm
# File:dispatch.py
from trmd.handlers.callback_context import CallbackContext
from trmd.handlers.menu_button import MenuButtonHandler
from trmd.handlers.notice import NoticeHandler
from trmd.handlers.pay import PayHandler
from trmd.handlers.back import BackHandler
from trmd.handlers.task_assign import TaskAssignHandler
from trmd.handlers.listen_info import ListenInfoHandler
from trmd.handlers.lookup_auth_info import LookupAuthInfoHandler
from trmd.handlers.view_auth_list import ViewAuthListHandler
from trmd.handlers.add_auth import AddAuthHandler
from trmd.handlers.cancel_auth_input import CancelAuthInputHandler
from trmd.handlers.shutdown import ShutdownHandler
from trmd.handlers.settings import SettingsHandler
from trmd.handlers.table import TableHandler
from trmd.handlers.upload_download_setting import UploadDownloadSettingHandler
from trmd.handlers.download_type import DownloadTypeHandler
from trmd.handlers.forward_type import ForwardTypeHandler
from trmd.handlers.listen_remove import ListenRemoveHandler
from trmd.handlers.auth_user import AuthUserHandler
from trmd.handlers.download_chat import DownloadChatHandler
from trmd.handlers.command_button import CommandButtonHandler

CALLBACK_HANDLERS: tuple = (
    MenuButtonHandler(),
    NoticeHandler(),
    PayHandler(),
    BackHandler(),
    TaskAssignHandler(),
    ListenInfoHandler(),
    LookupAuthInfoHandler(),
    ViewAuthListHandler(),
    AddAuthHandler(),
    CancelAuthInputHandler(),
    ShutdownHandler(),
    SettingsHandler(),
    TableHandler(),
    UploadDownloadSettingHandler(),
    DownloadTypeHandler(),
    ForwardTypeHandler(),
    ListenRemoveHandler(),
    AuthUserHandler(),
    DownloadChatHandler(),
    CommandButtonHandler()
)


async def dispatch_callback_data(ctx: CallbackContext) -> None:
    """按注册表顺序分发回调,首个匹配的处理器负责处理。"""
    for handler in CALLBACK_HANDLERS:
        if handler.match(ctx.data):
            await handler.handle(ctx)
            return None
