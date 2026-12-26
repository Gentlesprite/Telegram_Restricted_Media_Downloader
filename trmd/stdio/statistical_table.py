# coding=UTF-8
# Author:Gentlesprite
# Software:PyCharm
# File:statistical_table.py
import os
import sys
import csv
import datetime

from typing import (
    List,
    Union
)
from enum import Enum
import pyrogram

from pyrogram import __version__ as pyrogram_version  # noqa.

from trmd import (
    log,
    __version__,
    VERSION_WITH_COMMIT
)
from trmd.remote import rc
from trmd.language import _
from trmd.utils import (
    is_docker,
    check_update,
    normalize_msgid
)
from trmd.enums import (
    UploadStatus,
    ProcessConfig
)
from trmd.stdio.panel_table import PanelTable
from trmd.stdio.meta_data import MetaData


class StatisticalTable:
    def __init__(self):
        self.skip_video, self.skip_photo, self.skip_document, self.skip_audio, self.skip_voice, self.skip_animation, self.skip_video_note, self.skip_live_photo = set(), set(), set(), set(), set(), set(), set(), set()
        self.success_video, self.success_photo, self.success_document, self.success_audio, self.success_voice, self.success_animation, self.success_video_note, self.success_live_photo = set(), set(), set(), set(), set(), set(), set(), set()
        self.failure_video, self.failure_photo, self.failure_document, self.failure_audio, self.failure_voice, self.failure_animation, self.failure_video_note, self.failure_live_photo = set(), set(), set(), set(), set(), set(), set(), set()

    def print_count_table(
            self,
            export: bool = False,
            only_export: bool = False,
            as_panels: bool = False,
            export_directory: str = os.path.join(
                os.path.dirname(os.path.abspath(sys.argv[0])),
                'DownloadRecordForm',
                'CountForm'
            )
    ) -> Union[bool, None, List[str]]:
        """打印统计的下载信息的表格。"""
        success_video: int = len(self.success_video)  # noqa.
        failure_video: int = len(self.failure_video)
        skip_video: int = len(self.skip_video)
        success_photo: int = len(self.success_photo)
        failure_photo: int = len(self.failure_photo)
        skip_photo: int = len(self.skip_photo)
        success_document: int = len(self.success_document)
        failure_document: int = len(self.failure_document)
        skip_document: int = len(self.skip_document)
        success_audio: int = len(self.success_audio)
        failure_audio: int = len(self.failure_audio)
        skip_audio: int = len(self.skip_audio)
        success_voice: int = len(self.success_voice)  # noqa.
        failure_voice: int = len(self.failure_voice)
        skip_voice: int = len(self.skip_voice)
        success_animation: int = len(self.success_animation)
        failure_animation: int = len(self.failure_animation)
        skip_animation: int = len(self.skip_animation)
        success_video_note: int = len(self.success_video_note)
        failure_video_note: int = len(self.failure_video_note)
        skip_video_note: int = len(self.skip_video_note)
        success_live_photo: int = len(self.success_live_photo)
        failure_live_photo: int = len(self.failure_live_photo)
        skip_live_photo: int = len(self.skip_live_photo)
        total_video: int = sum([success_video, failure_video, skip_video])
        total_photo: int = sum([success_photo, failure_photo, skip_photo])
        total_document: int = sum([success_document, failure_document, skip_document])
        total_audio: int = sum([success_audio, failure_audio, skip_audio])
        total_voice: int = sum([success_voice, failure_voice, skip_voice])
        total_animation: int = sum([success_animation, failure_animation, skip_animation])
        total_video_note: int = sum([success_video_note, failure_video_note, skip_video_note])
        total_live_photo: int = sum([success_live_photo, failure_live_photo, skip_live_photo])
        table_data = [
            [_('Video'), success_video, failure_video, skip_video, total_video],
            [_('Photo'), success_photo, failure_photo, skip_photo, total_photo],
            [_('Document'), success_document, failure_document, skip_document, total_document],
            [_('Audio'), success_audio, failure_audio, skip_audio, total_audio],
            [_('Voice'), success_voice, failure_voice, skip_voice, total_voice],
            [_('Animation'), success_animation, failure_animation, skip_animation, total_animation],
            [_('Video note'), success_video_note, failure_video_note, skip_video_note, total_video_note],
            [_('Live photo'), success_live_photo, failure_live_photo, skip_live_photo, total_live_photo],
            [_('Total'),
             sum([success_video, success_photo, success_document, success_audio, success_voice, success_animation,
                  success_video_note, success_live_photo]),
             sum([failure_video, failure_photo, failure_document, failure_audio, failure_voice, failure_animation,
                  failure_video_note, failure_live_photo]),
             sum([skip_video, skip_photo, skip_document, skip_audio, skip_voice, skip_animation, skip_video_note,
                  skip_live_photo]),
             sum([total_video, total_photo, total_document, total_audio, total_voice, total_animation,
                  total_video_note, total_live_photo]),
             ]
        ]
        if len(table_data) < 3:
            log.error(_('Failed to output the count table due to "invalid table data"'))
            return False
        check_count: int = 0
        for row in table_data:
            for count in row:
                if isinstance(count, int):
                    check_count += count
        if check_count == 0:
            log.debug(_('Failed to generate the count table due to "no downloads"'))
            return False
        title: str = _('Media download statistics')
        header: tuple = (_('Type & status'), _('Successful download'), _('Failed download'), _('Skipped download'),
                         _('Total'))
        if export:
            try:
                export_directory: str = '/app/form/CountForm' if is_docker() else export_directory
                os.makedirs(export_directory, exist_ok=True)  # noqa.
                with open(
                        file=os.path.join(
                            export_directory,
                            _('{timestamp}_media_download_statistics.csv').format(
                                timestamp=datetime.datetime.now().strftime('%Y-%m-%d_%H-%M-%S')
                            )
                        ),
                        mode='w',
                        newline='',
                        encoding='utf-8-sig'
                ) as f:
                    writer = csv.writer(f)
                    writer.writerow(header)
                    writer.writerows(table_data)
            except Exception as e:
                log.error(_('Error exporting the media count table due to "{error}"').format(
                    error=e
                ))
                if only_export:
                    return None
        try:
            result: Union[bool, None, List[str]] = True
            if only_export is False:  # noqa.
                panel = PanelTable(
                    title=title,
                    header=header,
                    data=table_data
                )
                panel.print_meta()
                result = [panel] if as_panels else panel.to_markdown_chunks()
            return result
        except Exception as e:
            log.error(_('Error printing the media count table due to "{error}"').format(
                error=e
            ))
            return None

    @staticmethod
    def print_link_table(
            link_tasks: dict,
            export: bool = False,
            only_export: bool = False,
            as_panels: bool = False,
            export_directory: str = os.path.join(
                os.path.dirname(os.path.abspath(sys.argv[0])),
                'DownloadRecordForm',
                'LinkForm'
            )
    ) -> Union[bool, None, List[str]]:
        """打印统计的下载链接信息的表格。"""
        try:
            data: list = []
            for index, (link, task) in enumerate(link_tasks.items(), start=1):
                complete_num = int(task.complete_num)
                member_num = int(task.member_num)
                try:
                    rate = round(complete_num / member_num * 100, 2)
                except ZeroDivisionError:
                    rate = 0
                complete_rate = f'{complete_num}/{member_num}[{rate}%]'
                file_names: Union[set, str] = task.file_name
                error_msg = task.error_msg
                if not error_msg:
                    error_info = ''
                elif 'all_member' in error_msg:
                    error_info = str(error_msg.get('all_member'))
                else:
                    for fn in error_msg.keys():
                        file_names.add(fn)
                    error_info = '\n'.join([f'{fn}: {err}' for fn, err in error_msg.items()])
                file_names = '\n'.join(sorted(file_names))
                data.append([index, link, file_names, complete_rate, error_info])

            if not data:
                log.debug(_('Failed to generate the download link table due to "no downloads"').format(
                ))
                return False
            title: str = _('Download link statistics')
            header: tuple = (_('No.'), _('Link'), _('File name'), _('Completion rate'), _('Error message'))
            if export:
                try:
                    export_directory: str = '/app/form/LinkForm' if is_docker() else export_directory
                    os.makedirs(export_directory, exist_ok=True)  # noqa.
                    with open(file=os.path.join(
                            export_directory,
                            _('{timestamp}_download_link_statistics.csv').format(
                                timestamp=datetime.datetime.now().strftime('%Y-%m-%d_%H-%M-%S')
                            )
                    ),
                            mode='w',
                            newline='',
                            encoding='utf-8-sig'
                    ) as f:
                        writer = csv.writer(f)
                        writer.writerow(header)
                        writer.writerows(data)
                except Exception as e:
                    log.error(_('Error exporting the download link table due to "{error}"').format(
                        error=e
                    ))
                    if only_export:
                        return None
            result: Union[bool, None, List[str]] = True
            if only_export is False:  # noqa.
                panel = PanelTable(
                    title=title,
                    header=header,
                    data=data,
                    show_lines=True
                )
                panel.print_meta()
                result = [panel] if as_panels else panel.to_markdown_chunks()
            return result
        except Exception as e:
            log.error(_('Error printing the download link table due to "{error}"').format(
                error=e
            ))
            return None

    @staticmethod
    def print_upload_table(
            upload_tasks: set,
            export: bool = False,
            only_export: bool = False,
            as_panels: bool = False,
            export_directory: str = os.path.join(
                os.path.dirname(os.path.abspath(sys.argv[0])),
                'UploadRecordForm',
                'Normal'
            )
    ) -> Union[bool, None, List[str]]:
        """打印统计的上传信息的表格。"""
        tasks = list(upload_tasks)
        if not tasks:
            log.debug(_('Failed to generate the upload table due to "no uploads"'))
            return False
        meta_table_title: str = _('Upload task statistics')
        meta_table_header: tuple = (
            _('No.'),
            _('Channel'),
            _('File'),
            _('File size'),
            _('Status'),
            _('Auto-delete after upload'),
            _('Error info')
        )
        meta_table_data = []
        for index, task in enumerate(tasks, start=1):
            if isinstance(task.status, Enum):
                status = _(normalize_msgid(str(task.status.value)))
            else:
                status = _(normalize_msgid(str(task.status)))
            delete = _('Yes') if getattr(task, 'with_delete', False) else _('No')
            error_msg = getattr(task, 'error_msg', False) or ''
            row = [
                index,
                str(task.chat_id) if task.chat_id else _('Unknown'),
                task.file_path,
                MetaData.suitable_units_display(task.file_size),
                status,
                delete,
                error_msg
            ]
            meta_table_data.append(row)

        # 检查数据有效性。
        if len(meta_table_data) < 1:
            return False
        count_table_title = _('Media upload statistics')
        count_table_header: tuple = (_('Status'), _('Quantity'))
        pending_tasks = len([t for t in tasks if t.status == UploadStatus.PENDING])
        uploading_tasks = len([t for t in tasks if t.status == UploadStatus.UPLOADING])
        success_tasks = len([t for t in tasks if t.status == UploadStatus.SUCCESS])
        failure_tasks = len([t for t in tasks if t.status == UploadStatus.FAILURE])
        sent_tasks = len([t for t in tasks if t.status == UploadStatus.SENT])
        cancelled_tasks = len([t for t in tasks if t.status == UploadStatus.CANCELLED])
        delete_tasks = len([t for t in tasks if getattr(t, 'with_delete', False)])
        total_tasks = len(tasks)
        total_size = sum(task.file_size for task in tasks)
        count_table_data = [
            [_('Pending'), pending_tasks],
            [_('Uploading'), uploading_tasks],
            [_('Success'), success_tasks],
            [_('Failure'), failure_tasks],
            [_('Sent'), sent_tasks],
            [_('Cancelled'), cancelled_tasks],
            [_('Auto-delete'), delete_tasks],
            [_('Total'), total_tasks]
        ]

        if export:
            try:
                export_directory: str = '/app/form/Normal' if is_docker() else export_directory
                os.makedirs(export_directory, exist_ok=True)
                timestamp = datetime.datetime.now().strftime('%Y-%m-%d_%H-%M-%S')
                filename = _('{timestamp}_upload_task_statistics.csv').format(timestamp=timestamp)

                with open(
                        file=os.path.join(export_directory, filename),
                        mode='w',
                        newline='',
                        encoding='utf-8-sig'
                ) as f:
                    writer = csv.writer(f)
                    writer.writerow([meta_table_title])
                    writer.writerow(meta_table_header)
                    for row in meta_table_data:
                        writer.writerow(row)

                    writer.writerow([])
                    writer.writerow([count_table_title])
                    for row in count_table_data:
                        writer.writerow(row)

                    writer.writerow([])
                    writer.writerow(
                        [_('Average size'), MetaData.suitable_units_display(
                            total_size / total_tasks if total_tasks > 0 else 0)]
                    )
                    writer.writerow(
                        [_('Total size'), MetaData.suitable_units_display(
                            total_size)]
                    )

                log.info(_('Upload task statistics table exported: {path}').format(
                    path=os.path.join(export_directory, filename)
                ))

            except Exception as e:
                log.error(_('Error exporting the upload task table due to "{error}"').format(
                    error=e
                ))
                if only_export:
                    return None

        try:
            result: Union[bool, None, List[str]] = True
            if only_export is False:  # noqa.
                meta_panel = PanelTable(
                    title=meta_table_title,
                    header=meta_table_header,
                    data=meta_table_data,
                    show_lines=True
                )
                count_panel = PanelTable(
                    title=count_table_title,
                    header=count_table_header,
                    data=count_table_data,
                    show_lines=False
                )
                # 终端与消息均按"媒体上传统计在上、上传任务统计在下"的顺序展示。
                count_panel.print_meta()
                meta_panel.print_meta()
                if as_panels:
                    result = [count_panel, meta_panel]
                else:
                    # 两张表合并为一条消息发送:计数表很短,直接拼在元信息表首个分片之前,
                    # 这样首片即含两表,不会再多出一条无键盘的消息(元信息表超长时后续分片仍逐条追加)。
                    meta_chunks = meta_panel.to_markdown_chunks()
                    meta_chunks[0] = f'{count_panel.to_markdown()}\n\n{meta_chunks[0]}'
                    result = meta_chunks
            return result

        except Exception as e:
            log.error(_('Error printing the upload task table due to "{error}"').format(
                error=e
            ))
            return None

    @staticmethod
    def print_config_table(user_config) -> None:
        """打印用户所填写配置文件的表格。"""
        try:
            if user_config.enable_proxy:
                proxy_key: list = []
                proxy_value: list = []
                for i in user_config.proxy.items():
                    if i[0] not in ['enable_proxy', 'username', 'password']:
                        key, value = i
                        proxy_key.append(key)
                        proxy_value.append(value)
                proxy_table = PanelTable(title=_('Proxy configuration'), header=tuple(proxy_key), data=[proxy_value])
                proxy_table.print_meta()
        except Exception as e:
            log.error(_('Error printing the proxy config table due to "{error}"').format(
                error=e
            ))
        try:
            if not user_config.links:
                pass  # 允许links留空(网页向导可留空),跳过链接内容表。
            elif os.path.isdir(user_config.links):
                log.warning(
                    _('"{links}" is a folder, not a .txt file, please re-enter the path to the media link text file.').format(
                        links=user_config.links
                    ))
            else:
                with open(file=user_config.links, mode='r', encoding='UTF-8') as j:
                    res: list = [content.strip() for content in j.readlines() if content.strip()]
                if res:
                    format_res: list = []
                    for i in enumerate(res, start=1):
                        format_res.append(list(i))
                    link_table = PanelTable(
                        title=_('Link content'),
                        header=(_('No.'), _('Link')),
                        data=format_res
                    )
                    link_table.print_meta()
        except FileNotFoundError:
            log.warning(_('Unable to read the media link file; it may have been deleted.'))
        except (PermissionError, AttributeError) as e:  # v1.1.3 用户错误填写路径提示。
            log.error(_('Error reading "{links}" due to "{error}"').format(
                links=user_config.links,
                error=e
            ))
        except Exception as e:
            log.error(_('Error printing the link content table due to "{error}"').format(
                error=e
            ))
        try:
            _dtype: list = user_config.download_type.copy()  # 浅拷贝赋值给_dtype,避免传入函数后改变原数据。
            data: list = [
                [_('Video'),
                 ProcessConfig.get_dtype(_dtype).get('video', False)
                 ],
                [_('Photo'),
                 ProcessConfig.get_dtype(_dtype).get('photo', False)
                 ],
                [_('Document'),
                 ProcessConfig.get_dtype(_dtype).get('document', False)
                 ],
                [_('Audio'),
                 ProcessConfig.get_dtype(_dtype).get('audio', False)
                 ],
                [_('Voice'),
                 ProcessConfig.get_dtype(_dtype).get('voice', False)
                 ],
                [_('Animation'),
                 ProcessConfig.get_dtype(_dtype).get('animation', False)
                 ],
                [_('Video note'),
                 ProcessConfig.get_dtype(_dtype).get('video_note', False)
                 ],
                [_('Live photo'),
                 ProcessConfig.get_dtype(_dtype).get('live_photo', False)
                 ]
            ]
            download_type_table = PanelTable(
                title=_('Download types'),
                header=(_('Type'), _('Download or not')),
                data=data
            )
            download_type_table.print_meta()
        except Exception as e:
            log.error(_('Error printing the download type table due to "{error}"').format(
                error=e
            ))

    @staticmethod
    def print_env_table(user_config):
        update_version: str = check_update(
            remote_version=rc.cached_config().get('version', __version__),
            local_version=__version__
        )
        log.info(
            _('Platform: "{platform}", Python version: "{python_version}", latest version: "{latest_version}", Pyrogram version: "{pyrogram_version}".').format(
                platform=user_config.platform,
                python_version=sys.version.split()[0],
                latest_version=update_version if update_version else __version__,
                pyrogram_version=pyrogram_version
            ))
        log.info(
            _('User config file: "{config_path}", save directory: "{save_directory}", session directory: "{work_directory}", cache directory: "{temp_directory}".').format(
                config_path=user_config.config_path,
                save_directory=user_config.save_directory,
                work_directory=user_config.work_directory,
                temp_directory=user_config.temp_directory
            ))
        log.info(_('Use system proxy: "{enable_proxy}".').format(enable_proxy=user_config.enable_proxy))
        PanelTable(
            title=_('Runtime environment'),
            header=(_('Name'), _('Value')),
            data=[
                [_('Platform'), user_config.platform],
                [_('Python version'), sys.version.split()[0]],
                [_('TRMD version'),
                 f'{VERSION_WITH_COMMIT}({update_version}⬆)' if update_version else VERSION_WITH_COMMIT],
                [_('Pyrogram version'), pyrogram_version],
                [_('User config file'), user_config.config_path],
                [_('Save directory'), user_config.save_directory],
                [_('Session directory'), user_config.work_directory],
                [_('Temp directory'), user_config.temp_directory],
                [_('Use system proxy'), user_config.enable_proxy]
            ],
            show_lines=True
        ).print_meta()
