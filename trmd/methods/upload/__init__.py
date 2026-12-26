# coding=UTF-8
# Author:Gentlesprite
# Software:PyCharm
# File:__init__.py
from .notify_waiters import NotifyWaiters
from .resume_upload import ResumeUpload
from .send_media_worker import SendMediaWorker
from .send_media_group import SendMediaGroup
from .send_media import SendMedia
from .get_video_info import GetVideoInfo
from .get_input_media_document import GetInputMediaDocument
from .create_upload_task import CreateUploadTask
from .add_upload_task import AddUploadTask
from .reuse_upload import ReuseUpload
from .storage_upload import StorageUpload
from .upload_complete_callback import UploadCompleteCallback
from .download_upload import DownloadUpload
from .get_upload_link_from_bot import GetUploadLinkFromBot


class UploadMethods(
    GetUploadLinkFromBot,
    NotifyWaiters,
    ResumeUpload,
    SendMediaWorker,
    SendMediaGroup,
    SendMedia,
    GetVideoInfo,
    GetInputMediaDocument,
    CreateUploadTask,
    AddUploadTask,
    ReuseUpload,
    StorageUpload,
    UploadCompleteCallback,
    DownloadUpload,
):
    pass
