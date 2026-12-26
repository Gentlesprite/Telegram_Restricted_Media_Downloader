# coding=UTF-8
# Author:Gentlesprite
# Software:PyCharm
# File:add_download_task.py
from functools import partial

from typing import Union, Optional

import pyrogram

from trmd import (
    log,
    console
)
from trmd.language import _
from trmd.types import DownloadTask
from trmd.stdio import MetaData
from trmd.utils import (
    ChatInfo,
    collect_message_id,
    get_message_dtype,
    truncate_display_filename,
    normalize_msgid
)
from trmd.path_tool import is_file_duplicate
from trmd.enums import DownloadStatus


class AddDownloadTask:
    async def add_download_task(
            self,
            chat_id: Union[str, int],
            link_type: str,
            link: str,
            message: Union[pyrogram.types.Message, list],
            retry: dict,
            with_upload: Optional[dict] = None,
            diy_download_type: Optional[list] = None
    ) -> None:
        retry_count = retry.get('count')
        retry_id = retry.get('id')
        if isinstance(message, list):
            for _message in message:
                if retry_count != 0:
                    if _message.id == retry_id:
                        await self.add_download_task(chat_id, link_type, link, _message, retry, with_upload,
                                                     diy_download_type)
                        break
                else:
                    await self.add_download_task(chat_id, link_type, link, _message, retry, with_upload,
                                                 diy_download_type)
        else:
            _task = None
            task: DownloadTask = DownloadTask.get_or_create(link)
            download_type: list = diy_download_type if diy_download_type else self.user_config.download_type
            valid_dtype: str = get_message_dtype(message, download_type)  # 按下载配置判定消息类型,实况照片是否优先取决于配置。
            if valid_dtype in download_type:
                # 如果是匹配到的消息类型就创建任务。
                console.log(
                    _('「📥Download task」[Channel]:"{chat_id}",[Link]:"{link}",[Link type]:{link_type}.').format(
                        chat_id=chat_id,
                        link=link,
                        link_type=_(link_type)
                    )
                )
                task.set_item_status(message_id=message.id, status=DownloadStatus.DOWNLOADING)
                # 若保存路径含 %MESSAGE_ID% 通配符,预取媒体组成员 id 列表并缓存。
                # collect_message_id 内部自行判断是否含通配符,命中缓存则不再发请求。
                await collect_message_id(message, self.user_config.save_directory, self.media_group_ids_cache)
                file_id, temp_file_path, sever_file_size, file_name, save_directory, format_file_size = \
                    self.get_media_meta(
                        message=message,
                        dtype=valid_dtype).values()
                retry['id'] = file_id
                if is_file_duplicate(
                        save_directory=save_directory,
                        sever_file_size=sever_file_size
                ):  # 检测是否存在。
                    self.download_complete_callback(
                        sever_file_size=sever_file_size,
                        temp_file_path=temp_file_path,
                        link=link,
                        message=message,
                        file_name=file_name,
                        retry_count=retry_count,
                        file_id=file_id,
                        format_file_size=format_file_size,
                        task_id=None,
                        with_upload=with_upload,
                        diy_download_type=diy_download_type,
                        _future=save_directory
                    )
                else:
                    console.log(_(
                        '「📥Download task」[File]:"{file}",[Size]:{size},[Type]:{type},[Status]:Downloading.'
                    ).format(
                        file=file_name,
                        size=format_file_size,
                        type=_(normalize_msgid(self.get_file_type(message, file_name, DownloadStatus.DOWNLOADING)))
                    ))
                    ChatInfo.add(chat=getattr(message, 'chat', None), chat_id=chat_id)
                    task_id = self.pb.progress.add_task(
                        description='📥',
                        channel=str(chat_id),
                        filename=truncate_display_filename(file_name),
                        fullname=file_name,  # 完整文件名供网页面板展示,filename按终端宽度截断仅供终端显示。
                        info=f'0.00B/{format_file_size}',
                        total=sever_file_size
                    )
                    task.update_member(
                        message_id=message.id,
                        status=DownloadStatus.DOWNLOADING,
                        name=file_name,
                        size=format_file_size,
                        size_byte=sever_file_size,
                        date=str(getattr(message, 'date', '') or ''),
                        task_id=task_id
                    )
                    _task = self.loop.create_task(
                        self.resume_download(
                            message=message,
                            file_name=temp_file_path,
                            progress=self.pb.download,
                            progress_args=(
                                sever_file_size,
                                self.pb.progress,
                                task_id
                            ),
                            compare_size=sever_file_size,
                            download_type=valid_dtype
                        )
                    )
                    # 复用现有item记录协程句柄,网页取消时直接cancel打断任意层级的限流等待。
                    running_item: Union[dict, None] = task.items.get(message.id)
                    if running_item is not None:
                        running_item['task'] = _task
                    self.increase_task_num()
                    MetaData.print_current_task_num(
                        prompt=_('[Current download tasks]'),
                        num=self.current_task_num
                    )
                    _task.add_done_callback(
                        partial(
                            self.download_complete_callback,
                            sever_file_size,
                            temp_file_path,
                            link,
                            message,
                            file_name,
                            retry_count,
                            file_id,
                            format_file_size,
                            task_id,
                            with_upload,
                            diy_download_type
                        )
                    )
            else:
                task.remove_item(message_id=message.id)  # 被忽略的类型直接出队。
                task.member_num = max(task.member_num - 1, 0)  # 不支持或被忽略的类型不计入总数,避免链接状态的剩余条数无法归零。
                _error = _('Unsupported or ignored type (cancelled)')
                try:
                    __, ___, sever_file_size, file_name, ____, format_file_size = self.get_media_meta(
                        message=message,
                        dtype=valid_dtype
                    ).values()
                    if file_name:
                        console.log(
                            _('「📥Download task」[File]:"{file}",[Size]:{size},[Type]:{type},[Status]:Skipped.').format(
                                file=file_name,
                                size=format_file_size,
                                type=_(
                                    normalize_msgid(self.get_file_type(message, file_name, DownloadStatus.SKIP)))
                            )
                        )
                        task.set_error(key=file_name, value=_error)
                        task.update_member(
                            message_id=message.id,
                            status=DownloadStatus.SKIP,
                            name=file_name,
                            size=format_file_size,
                            size_byte=sever_file_size,
                            date=str(getattr(message, 'date', '') or ''),
                            note=_error
                        )
                    else:
                        raise Exception(_('Unsupported or ignored type'))
                except Exception as e:
                    task.set_error(value=_error)
                    task.update_member(message_id=message.id, status=DownloadStatus.SKIP, note=_error)
                    console.log(
                        _('「📥Download task」[Channel]:"{chat_id}",[Link]:"{link}",[Link type]:{error}').format(
                            chat_id=chat_id,
                            link=link,
                            error=_error
                        )
                    )
                    log.info(
                        _('Skipped downloading "{link}", unsupported or ignored type due to "{error}"').format(
                            link=link,
                            error=e
                        ))
            self.queue.put_nowait(_task) if _task else None
