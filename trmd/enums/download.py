# coding=UTF-8
# Author:Gentlesprite
# Software:PyCharm
# File:download.py
from dataclasses import (
    dataclass,
    field
)
from typing import (
    Union,
    Optional
)


class LinkType:
    SINGLE: str = 'single'
    GROUP: str = 'group'
    COMMENT: str = 'comment'
    TOPIC: str = 'topic'


@dataclass
class Link:
    # https://github.com/tangyoha/telegram_media_downloader/blob/master/utils/format.py#L14
    group_id: Union[str, int, None] = None
    post_id: Optional[int] = None
    comment_id: Optional[int] = None
    topic_id: Optional[int] = None


@dataclass
class KeywordFilter:
    keyword: dict = field(default_factory=dict)
    match_caption: bool = True
    match_file_name: bool = False
    case_sensitive: bool = False


@dataclass
class DateRangeFilter:
    start_date: Optional[float] = None
    end_date: Optional[float] = None
    adjust_step: int = 1
    start_date_snapshot: Optional[float] = None
    end_date_snapshot: Optional[float] = None


@dataclass
class DownloadTypeFilter:
    video: bool = True
    photo: bool = True
    document: bool = True
    audio: bool = True
    voice: bool = True
    animation: bool = True
    video_note: bool = True
    live_photo: bool = True


class DownloadType:
    VIDEO: str = 'video'
    PHOTO: str = 'photo'  # 无file_name属性。
    DOCUMENT: str = 'document'
    AUDIO: str = 'audio'
    VOICE: str = 'voice'  # 无file_name属性。
    ANIMATION: str = 'animation'
    VIDEO_NOTE: str = 'video_note'
    LIVE_PHOTO: str = 'live_photo'  # 无file_name属性。

    def __iter__(self):
        for key, value in vars(self.__class__).items():
            if not key.startswith('_') and not callable(value):  # 排除特殊方法和属性。
                yield value


class DownloadStatus:
    PENDING: str = 'pending'
    DOWNLOADING: str = 'downloading'
    SUCCESS: str = 'success'
    FAILURE: str = 'failure'
    SKIP: str = 'skip'
    RETRY: str = 'retry'
    CANCELLED: str = 'cancelled'


class SaveDirectoryPrefix:
    CHAT_ID: str = '%CHAT_ID%'
    CHAT_NAME: str = '%CHAT_NAME%'
    MIME_TYPE: str = '%MIME_TYPE%'
    MESSAGE_ID: str = '%MESSAGE_ID%'
    MESSAGE_ID_WITH_ENTITIES: str = '%MESSAGE_ID_WITH_ENTITIES%'

    def __iter__(self):
        for key, value in vars(self.__class__).items():
            if not key.startswith('_') and not callable(value):  # 排除特殊方法和属性。
                yield value


class ConnectionState:
    CONNECTED: str = 'connected'
    CONNECTING: str = 'connecting'


class WaitingKind:
    NONE: str = 'none'
    RECONNECT: str = 'reconnect'
    FLOOD: str = 'flood'
