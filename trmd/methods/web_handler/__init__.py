# coding=UTF-8
# Author:Gentlesprite
# Software:PyCharm
# File:__init__.py
from .base import WebHandlerBase
from .do_get import DoGet
from .do_post import DoPost
from .replace_body_tag import ReplaceBodyTag
from .config_do_get import ConfigDoGet
from .config_do_post import ConfigDoPost
from .response_config_page import ResponseConfigPage
from .log_message import LogMessage
from .check_auth import CheckAuth
from .get_cookie import GetCookie
from .response_unauthorized import ResponseUnauthorized
from .response_login import ResponseLogin
from .response_telegram_state import ResponseTelegramState
from .response_telegram_login import ResponseTelegramLogin
from .response_login_link import ResponseLoginLink
from .response_session_cookie import ResponseSessionCookie
from .response_logout import ResponseLogout
from .response_body import ResponseBody
from .response_mo import ResponseMo
from .response_progress import ResponseProgress
from .response_storages import ResponseStorages
from .response_disk_usage import ResponseDiskUsage
from .read_json import ReadJson
from .response_remove_listener import ResponseRemoveListener
from .response_set_config import ResponseSetConfig
from .response_set_pause import ResponseSetPause
from .response_cancel_task import ResponseCancelTask
from .response_cancel_upload import ResponseCancelUpload
from .response_static import ResponseStatic


class WebHandlerMethods(
    WebHandlerBase,
    DoGet,
    DoPost,
    ReplaceBodyTag,
    ConfigDoGet,
    ConfigDoPost,
    ResponseConfigPage,
    LogMessage,
    CheckAuth,
    GetCookie,
    ResponseUnauthorized,
    ResponseLogin,
    ResponseTelegramState,
    ResponseTelegramLogin,
    ResponseLoginLink,
    ResponseSessionCookie,
    ResponseLogout,
    ResponseBody,
    ResponseMo,
    ResponseProgress,
    ResponseStorages,
    ResponseDiskUsage,
    ReadJson,
    ResponseRemoveListener,
    ResponseSetConfig,
    ResponseSetPause,
    ResponseCancelTask,
    ResponseCancelUpload,
    ResponseStatic,
):
    pass
