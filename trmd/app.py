# coding=UTF-8
# Author:Gentlesprite
# Software:PyCharm
# Time:2024-7-25 12:32:00
# File:app.py
import os
import time
import datetime
import subprocess

from typing import Union
from functools import wraps

import pyrogram

from trmd import (
    console,
    log,
    SOFTWARE_FULL_NAME,
    SOFTWARE_SHORT_NAME,
    VERSION_WITH_COMMIT
)
from trmd.language import _
from trmd.config import UserConfig
from trmd.stdio import StatisticalTable
from trmd.client import TelegramRestrictedMediaDownloaderClient

from trmd.utils import (
    get_message_dtype,
    AdjustableSemaphore
)
from trmd.enums import (
    DownloadType,
    DownloadStatus
)
from trmd.path_tool import (
    get_extension,
    validate_title,
    is_split_archive,
    truncate_filename,
    extract_full_extension
)


class Application:
    APP_VERSION: str = f'TRMD {VERSION_WITH_COMMIT}'
    DEVICE_MODEL: str = SOFTWARE_SHORT_NAME

    def __init__(self):
        self.user_config = UserConfig()
        self.statistical_table = StatisticalTable()
        self.client = self.build_client()
        self.check_download_type()
        self.current_task_num: int = 0
        self.is_paused: bool = False  # 全局暂停开关,为真时调度器不再派发新下载/上传,转发操作亦等待恢复。

    def build_client(self) -> TelegramRestrictedMediaDownloaderClient:
        """用填写的配置文件,构造pyrogram客户端。"""
        os.makedirs(self.user_config.work_directory, exist_ok=True)
        client = TelegramRestrictedMediaDownloaderClient(
            name=SOFTWARE_FULL_NAME.replace(' ', ''),
            api_id=self.user_config.api_id,
            api_hash=self.user_config.api_hash,
            proxy=self.user_config.proxy if self.user_config.enable_proxy else None,
            workdir=self.user_config.work_directory,
            app_version=Application.APP_VERSION,
            device_model=Application.DEVICE_MODEL
        )
        # 用容量可调的信号量,网页面板修改并发数时只调整额度,不会丢弃正在传输所占用的名额。
        client.get_file_semaphore = AdjustableSemaphore(self.user_config.max_download_task)
        client.save_file_semaphore = AdjustableSemaphore(self.user_config.max_upload_task)
        return client

    def process_shutdown(self, second: int) -> None:
        """处理关机逻辑。"""
        self.shutdown_task(second=second) if self.user_config.config.get('is_shutdown') else None

    def get_temp_file_path(
            self,
            message: pyrogram.types.Message,
            dtype: str
    ) -> str:
        """获取下载文件时的临时保存路径。"""

        def splice_chat_id(_file_name) -> str:
            try:
                chat_id: str = str(getattr(message.chat, 'id', 0))
                if chat_id:
                    temp_directory_with_chat_id: str = os.path.join(self.user_config.temp_directory, chat_id)
                    os.makedirs(temp_directory_with_chat_id, exist_ok=True)
                    _file: str = os.path.join(temp_directory_with_chat_id, validate_title(_file_name))
                else:
                    raise ValueError(_('chat id is empty'))
            except Exception as e:
                _file: str = os.path.join(self.user_config.temp_directory, validate_title(_file_name))
                log.warning(_('Failed to get channel id while joining temporary path due to "{error}"').format(
                    error=e
                ))
            return _file

        os.makedirs(self.user_config.temp_directory, exist_ok=True)
        dt = DownloadFileName(message=message, download_type=dtype)
        if dtype in (DownloadType.VIDEO, DownloadType.VIDEO_NOTE):
            file_name: str = dt.get_video_filename()
        elif dtype in (DownloadType.PHOTO, DownloadType.LIVE_PHOTO):
            file_name: str = dt.get_photo_filename()
        elif dtype == DownloadType.DOCUMENT:
            file_name: str = dt.get_document_filename()
        elif dtype in (DownloadType.AUDIO, DownloadType.VOICE, DownloadType.ANIMATION):
            file_name: str = dt.get_filename()
        else:
            file_id = getattr(message, 'id', '0')
            time_format = '%Y-%m-%d_%H-%M-%S'
            file_name: str = f'{file_id} - {datetime.datetime.now().strftime(time_format)}.unknown'
        return truncate_filename(splice_chat_id(file_name))

    def on_record(func):  # noqa.

        @wraps(func)  # noqa.
        def wrapper(self, *args):
            res = func(self, *args)  # noqa.
            download_type = res
            i, file_name, download_status = args
            self.update_download_status(download_type, download_status, file_name)
            return res

        return wrapper

    def increase_task_num(self) -> None:
        """递增当前下载任务数。"""
        self.current_task_num += 1

    def decrease_task_num(self) -> None:
        """递减当前下载任务数。"""
        self.current_task_num -= 1

    def update_download_status(
            self,
            download_type: str,
            download_status: str,
            file_name: str
    ):
        type_to_success = {
            DownloadType.PHOTO: self.statistical_table.success_photo,
            DownloadType.VIDEO: self.statistical_table.success_video,
            DownloadType.DOCUMENT: self.statistical_table.success_document,
            DownloadType.AUDIO: self.statistical_table.success_audio,
            DownloadType.VOICE: self.statistical_table.success_voice,
            DownloadType.ANIMATION: self.statistical_table.success_animation,
            DownloadType.VIDEO_NOTE: self.statistical_table.success_video_note,
            DownloadType.LIVE_PHOTO: self.statistical_table.success_live_photo
        }

        type_to_failure = {
            DownloadType.PHOTO: self.statistical_table.failure_photo,
            DownloadType.VIDEO: self.statistical_table.failure_video,
            DownloadType.DOCUMENT: self.statistical_table.failure_document,
            DownloadType.AUDIO: self.statistical_table.failure_audio,
            DownloadType.VOICE: self.statistical_table.failure_voice,
            DownloadType.ANIMATION: self.statistical_table.failure_animation,
            DownloadType.VIDEO_NOTE: self.statistical_table.failure_video_note,
            DownloadType.LIVE_PHOTO: self.statistical_table.failure_live_photo
        }

        type_to_skip = {
            DownloadType.PHOTO: self.statistical_table.skip_photo,
            DownloadType.VIDEO: self.statistical_table.skip_video,
            DownloadType.DOCUMENT: self.statistical_table.skip_document,
            DownloadType.AUDIO: self.statistical_table.skip_audio,
            DownloadType.VOICE: self.statistical_table.skip_voice,
            DownloadType.ANIMATION: self.statistical_table.skip_animation,
            DownloadType.VIDEO_NOTE: self.statistical_table.skip_video_note,
            DownloadType.LIVE_PHOTO: self.statistical_table.skip_live_photo
        }

        if download_status == DownloadStatus.SUCCESS:
            target_set = type_to_success[download_type]
        elif download_status == DownloadStatus.FAILURE:
            target_set = type_to_failure[download_type]
        elif download_status == DownloadStatus.SKIP:
            target_set = type_to_skip[download_type]
        else:
            return
        # 同一文件只计入一种状态:写入目标集合前,先从同类型的其它状态集合中移除该文件。
        # 成功记录为临时路径(带 .temp)、失败记录为最终路径,故按"去掉.temp后缀的归一化文件名"匹配。
        # 兼容同一文件重试成功的情况,又避免仅按basename误删其它同名但不同的文件。
        base_name: str = os.path.basename(str(file_name))
        norm_name: str = base_name[:-len('.temp')] if base_name.lower().endswith('.temp') else base_name
        for other_set in (type_to_success[download_type], type_to_failure[download_type], type_to_skip[download_type]):
            if other_set is target_set:
                continue
            other_set.discard(file_name)
            other_set.discard(norm_name)
            other_set.difference_update({
                i for i in other_set
                if (os.path.basename(str(i))[:-len('.temp')]
                    if os.path.basename(str(i)).lower().endswith('.temp')
                    else os.path.basename(str(i))) == norm_name
            })
        target_set.add(file_name)

    def get_download_type(self, message: pyrogram.types.Message, default_type: str) -> str:
        """获取消息的下载类型,只用于展示,不记录任何统计信息。"""
        return get_message_dtype(message, self.user_config.download_type) or default_type or 'unknown_type'

    @on_record  # noqa.
    def get_file_type(self, *args) -> str:
        message, file_name, download_type = args
        return self.get_download_type(message=message, default_type=download_type)

    def check_download_type(self) -> None:
        changed: bool = False
        for dtype in self.user_config.download_type[:]:  # 遍历副本,避免删除元素后跳过后续的项。
            if dtype not in DownloadType():
                self.user_config.download_type.remove(dtype)
                changed = True
                p = _('"{dtype}" is not a supported download type, removed.').format(dtype=dtype)
                console.log(p, style='#FF4689')
                log.info(p)
        if self.user_config.download_type:
            if changed:
                self.user_config.save_config(config=self.user_config.config)
            return None
        self.user_config.download_type = [__ for __ in DownloadType()]
        self.user_config.config['download_type'] = self.user_config.download_type
        self.user_config.save_config(config=self.user_config.config)
        console.log(_('No supported download type found, set to [#f08a5d]「default」[/#f08a5d] all supported types.'))

    def shutdown_task(self, second: int) -> None:
        """下载完成后自动关机的功能。"""
        try:
            if self.user_config.platform == 'Windows':
                shutdown_command: str = f'shutdown -s -t {second}'
                subprocess.Popen(shutdown_command, shell=True)  # 异步执行关机。
            else:
                shutdown_command: str = f'shutdown -h +{second // 60}'
                subprocess.Popen(shutdown_command, shell=True)  # 异步执行关机。
            # 实时显示倒计时。
            for remaining in range(second, 0, -1):
                console.print(_('Shutting down in {remaining} seconds, press 「CTRL+C」 to cancel.').format(
                    remaining=remaining
                ), end='\r', style='#ff4805')
                time.sleep(1)
            console.print(_('\nShutting down now!'), style='#f6ad00')
        except KeyboardInterrupt:  # 按下CTRL+C取消关机。
            cancel_flag: bool = False
            if self.user_config.platform == 'Windows':
                subprocess.Popen('shutdown -a', shell=True)
                cancel_flag: bool = True
            else:
                try:
                    # Linux/macOS 取消关机命令。
                    subprocess.Popen('shutdown -c', shell=True)
                    cancel_flag: bool = True
                except Exception as e:
                    log.warning(
                        _('Failed to cancel shutdown task, possibly not supported on this system due to "{error}"').format(
                            error=e
                        ))
            console.print(_('\nShutdown cancelled by the user!'), style='#4bd898') if cancel_flag else 0
        except Exception as e:
            log.error(
                _('Failed to run shutdown task, possibly automatic shutdown not supported on this system due to "{error}"').format(
                    error=e
                ))


class DownloadFileName:
    def __init__(
            self,
            message: pyrogram.types.Message,
            download_type: Union[str, 'DownloadType']
    ):
        self.message = message
        self.download_type = download_type

    def get_video_filename(self):
        """处理视频文件的文件名。"""
        default_mtype: str = 'video/mp4'  # v1.2.8 健全获取文件名逻辑。
        media_object = getattr(self.message, self.download_type)
        title: Union[str, None] = getattr(media_object, 'file_name', None)  # v1.2.8 修复当文件名不存在时,下载报错问题。
        try:
            if isinstance(title, str):
                if title.lower().startswith('video_'):  # v1.5.6 尝试修复以日期命名的标题重复下载的问题。
                    title = None
            if title is None:
                title: str = 'None'
            else:
                title: str = os.path.splitext(title)[0]
        except Exception as e:
            title: str = 'None'
            log.warning(_('Failed to get file name, renamed to "{title}" due to "{error}"').format(
                title=title,
                error=e
            ))
        return '{} - {}.{}'.format(
            getattr(self.message, 'id', '0'),
            title,
            get_extension(
                file_id=media_object.file_id,
                mime_type=getattr(media_object, 'mime_type', default_mtype),
                dot=False
            )
        )

    def get_photo_filename(self):
        """处理图片文件的文件名。"""
        default_mtype: str = 'image/jpg'  # v1.2.8 健全获取文件名逻辑。
        media_object = getattr(self.message, self.download_type)
        extension: str = 'unknown'
        if self.download_type == DownloadType.LIVE_PHOTO:
            media_object = getattr(self.message, DownloadType.LIVE_PHOTO)
            extension = 'mov'
        elif self.download_type == DownloadType.PHOTO:
            extension: str = get_extension(
                file_id=media_object.file_id,
                mime_type=default_mtype,
                dot=False
            )
        elif self.download_type == DownloadType.DOCUMENT:
            extension: str = get_extension(
                file_id=media_object.file_id,
                mime_type=getattr(media_object, 'mime_type', default_mtype),
                dot=False
            )
        return '{} - {}.{}'.format(
            getattr(self.message, 'id', '0'),
            getattr(media_object, 'file_unique_id', 'None'),
            extension
        )

    def get_document_filename(self):
        """处理文档文件的文件名。"""
        try:
            document_obj = getattr(self.message, self.download_type)
            _mime_type = getattr(document_obj, 'mime_type')
            if 'video' in _mime_type:
                return self.get_video_filename()
            elif 'image' in _mime_type:
                return self.get_photo_filename()
            elif _mime_type:
                origin_filename = getattr(document_obj, 'file_name', None)
                if origin_filename and is_split_archive(origin_filename):
                    log.warning(
                        _('Split archive "{filename}" detected; the original filename was kept to preserve volume references. Handle name conflicts manually.').format(
                            filename=origin_filename
                        ))
                    return origin_filename
                return self.get_filename()

        except (AttributeError, Exception) as e:
            log.info(_('Failed to find the extension of the document file due to "{error}"').format(
                error=e
            ))
            file_id = getattr(self.message, 'id', '0')
            time_format = '%Y-%m-%d_%H-%M-%S'
            return f'{file_id} - {datetime.datetime.now().strftime(time_format)}.unknown'

    def get_filename(self):
        try:
            origin_extension = None
            media_obj = getattr(self.message, self.download_type)
            _mime_type = getattr(media_obj, 'mime_type')
            _origin_file_name = getattr(media_obj, 'file_name', None)

            if _origin_file_name:
                origin_extension = extract_full_extension(_origin_file_name)

            if not origin_extension:
                origin_extension = get_extension(
                    file_id=media_obj.file_id,
                    mime_type=_mime_type,
                    dot=False
                )

            return '{} - {}.{}'.format(
                getattr(self.message, 'id', '0'),
                getattr(media_obj, 'file_unique_id', 'None'),
                origin_extension
            )
        except Exception as e:
            log.info(_('Failed to find the extension of the {download_type} file due to "{error}"').format(
                download_type=self.download_type,
                error=e
            ))
            file_id = getattr(self.message, 'id', '0')
            time_format = '%Y-%m-%d_%H-%M-%S'
            return f'{file_id} - {datetime.datetime.now().strftime(time_format)}.unknown'
