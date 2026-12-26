# coding=UTF-8
# Author:Gentlesprite
# Software:PyCharm
# File:__init__.py
from .base import WebBase
from .bind_port import BindPort
from .get_free_port import GetFreePort
from .get_web_directory import GetWebDirectory
from .format_seconds import FormatSeconds
from .start import Start
from .stop import Stop
from .print_meta import PrintMeta
from .check_session import CheckSession
from .logout import Logout
from .get_outer_links import GetOuterLinks
from .get_count import GetCount
from .get_link_progress import GetLinkProgress
from .get_members import GetMembers
from .format_queue_message import FormatQueueMessage
from .parse_queue_message import ParseQueueMessage
from .get_listeners import GetListeners
from .get_notices import GetNotices
from .get_storage import GetStorage
from .disk_usage import DiskUsage
from .cache_size import CacheSize
from .format_storage import FormatStorage
from .fill_storage_chat_names import FillStorageChatNames
from .remove_listener import RemoveListener
from .set_pause import SetPause
from .cancel_task import CancelTask
from .cancel_upload_task import CancelUploadTask
from .check_number_pair import CheckNumberPair
from .check_save_directory import CheckSaveDirectory
from .adjust_client_semaphores import AdjustClientSemaphores
from .wake_upload_waiters import WakeUploadWaiters
from .set_config import SetConfig
from .get_upload_tasks import GetUploadTasks
from .get_summary import GetSummary
from .format_channel import FormatChannel
from .get_tasks import GetTasks
from .snapshot import Snapshot
from .make_qr_svg import MakeQrSvg
from .error_code import ErrorCode
from .init_login import InitLogin
from .start_login import StartLogin
from .close_login import CloseLogin
from .wait_ready import WaitReady
from .login_snapshot import LoginSnapshot
from .dispatch import Dispatch
from .action import Action
from .check_existing_session import CheckExistingSession
from .drain_inputs import DrainInputs
from .drive import Drive
from .wait_qr import WaitQr
from .connect import Connect
from .terminate import Terminate
from .finish import Finish


class WebMethods(
    WebBase,
    BindPort,
    GetFreePort,
    GetWebDirectory,
    FormatSeconds,
    Start,
    Stop,
    PrintMeta,
    CheckSession,
    Logout,
    GetOuterLinks,
    GetCount,
    GetLinkProgress,
    GetMembers,
    FormatQueueMessage,
    ParseQueueMessage,
    GetListeners,
    GetNotices,
    GetStorage,
    DiskUsage,
    CacheSize,
    FormatStorage,
    FillStorageChatNames,
    RemoveListener,
    SetPause,
    CancelTask,
    CancelUploadTask,
    CheckNumberPair,
    CheckSaveDirectory,
    AdjustClientSemaphores,
    WakeUploadWaiters,
    SetConfig,
    GetUploadTasks,
    GetSummary,
    FormatChannel,
    GetTasks,
    Snapshot,
    MakeQrSvg,
    ErrorCode,
    InitLogin,
    StartLogin,
    CloseLogin,
    WaitReady,
    LoginSnapshot,
    Dispatch,
    Action,
    CheckExistingSession,
    DrainInputs,
    Drive,
    WaitQr,
    Connect,
    Terminate,
    Finish,
):
    pass
