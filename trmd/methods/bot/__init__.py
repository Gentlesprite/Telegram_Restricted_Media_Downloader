# coding=UTF-8
# Author:Gentlesprite
# Software:PyCharm
# File:__init__.py
from .base import BotBase
from .authorized_filter import AuthorizedFilter
from .require_root import RequireRoot
from .groups_lock import GroupsLock
from .add_handler import AddHandler
from .remove_handler import RemoveHandler
from .add_keyword_mode_handler import AddKeywordModeHandler
from .add_command_mode_handler import AddCommandModeHandler
from .start_command_guide import StartCommandGuide
from .handle_command_input import HandleCommandInput
from .process_error_message import ProcessErrorMessage
from .handle_keyword_input import HandleKeywordInput
from .check_download_range import CheckDownloadRange
from .get_download_link_from_bot import GetDownloadLinkFromBot
from .parse_download_command import ParseDownloadCommand
from .get_download_chat_link_from_bot import GetDownloadChatLinkFromBot
from .safe_process_message import SafeProcessMessage
from .menu_keyboard import MenuKeyboard
from .help import Help
from .start import Start
from .callback_data import CallbackDataMethod
from .table import Table
from .get_forward_link_from_bot import GetForwardLinkFromBot
from .get_upload_link_from_bot import GetUploadLinkFromBot
from .exit import Exit
from .on_listen import OnListen
from .listen_download import ListenDownload
from .listen_forward import ListenForward
from .cancel_listen import CancelListen
from .listen_info import ListenInfo
from .auth_user import AuthUser
from .add_authorized_user import AddAuthorizedUser
from .add_auth_mode_handler import AddAuthModeHandler
from .handle_auth_input import HandleAuthInput
from .show_auth_menu import ShowAuthMenu
from .show_authorized_users import ShowAuthorizedUsers
from .handle_forwarded_media import HandleForwardedMedia
from .done_notice import DoneNotice
from .start_bot import StartBot
from .send_message_to_bot import SendMessageToBot
from .update_text import UpdateText
from .safe_edit_message import SafeEditMessage
from .send_rich_table import SendRichTable


class BotMethods(
    BotBase,
    AuthorizedFilter,
    RequireRoot,
    GroupsLock,
    AddHandler,
    RemoveHandler,
    AddKeywordModeHandler,
    AddCommandModeHandler,
    StartCommandGuide,
    HandleCommandInput,
    ProcessErrorMessage,
    HandleKeywordInput,
    CheckDownloadRange,
    GetDownloadLinkFromBot,
    ParseDownloadCommand,
    GetDownloadChatLinkFromBot,
    SafeProcessMessage,
    MenuKeyboard,
    Help,
    Start,
    CallbackDataMethod,
    Table,
    GetForwardLinkFromBot,
    GetUploadLinkFromBot,
    Exit,
    OnListen,
    ListenDownload,
    ListenForward,
    CancelListen,
    ListenInfo,
    AuthUser,
    AddAuthorizedUser,
    AddAuthModeHandler,
    HandleAuthInput,
    ShowAuthMenu,
    ShowAuthorizedUsers,
    HandleForwardedMedia,
    DoneNotice,
    StartBot,
    SendMessageToBot,
    UpdateText,
    SafeEditMessage,
    SendRichTable,
):
    pass
