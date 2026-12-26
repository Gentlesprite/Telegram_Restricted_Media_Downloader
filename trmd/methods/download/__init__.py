# coding=UTF-8
# Author:Gentlesprite
# Software:PyCharm
# File:__init__.py
from .check_download_finish import CheckDownloadFinish
from .get_media_meta import GetMediaMeta
from .resume_download import ResumeDownload
from .retry_call import RetryCall
from .cancel_download_from_web import CancelDownloadFromWeb
from .cancel_upload_from_web import CancelUploadFromWeb
from .download_scheduler import DownloadScheduler
from .add_download_task import AddDownloadTask
from .download_complete_callback import DownloadCompleteCallback
from .download_chat import DownloadChat
from .track_download_chat_progress import TrackDownloadChatProgress
from .create_download_task import CreateDownloadTask
from .process_links import ProcessLinks
from .download_media_from_links import DownloadMediaFromLinks
from .stop import Stop
from .run import Run
from .env_save_directory import EnvSaveDirectory
from .add_web_storage import AddWebStorage
from .storage_download import StorageDownload
from .get_download_link_from_bot import GetDownloadLinkFromBot
from .start import Start
from .callback_data import CallbackData


class DownloadMethods(
    EnvSaveDirectory,
    AddWebStorage,
    StorageDownload,
    GetDownloadLinkFromBot,
    Start,
    CallbackData,
    CheckDownloadFinish,
    GetMediaMeta,
    ResumeDownload,
    RetryCall,
    CancelDownloadFromWeb,
    CancelUploadFromWeb,
    DownloadScheduler,
    AddDownloadTask,
    DownloadCompleteCallback,
    DownloadChat,
    TrackDownloadChatProgress,
    CreateDownloadTask,
    ProcessLinks,
    DownloadMediaFromLinks,
    Stop,
    Run,
):
    pass
