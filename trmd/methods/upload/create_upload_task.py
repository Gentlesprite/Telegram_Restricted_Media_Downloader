# coding=UTF-8
# Author:Gentlesprite
# Software:PyCharm
# File:create_upload_task.py
import os

from typing import Union

from pyrogram.errors.exceptions import (
    FilePartMissing,
    ChatAdminRequired,
    FilePartLengthInvalid
)
from pyrogram.errors.exceptions.bad_request_400 import ChannelPrivate as ChannelPrivate_400
from pyrogram.errors.exceptions.not_acceptable_406 import ChannelPrivate as ChannelPrivate_406

from trmd import console
from trmd.language import _
from trmd.types import UploadTask
from trmd.utils import (
    ChatInfo,
    parse_link,
    is_allow_upload,
    get_chat_with_notify
)
from trmd.enums import UploadStatus


class CreateUploadTask:
    async def create_upload_task(
            self,
            link: Union[str, int],
            upload_task: UploadTask
    ) -> None:
        if isinstance(link, str):
            if link.startswith('https://t.me/'):
                if link in self.valid_link_cache:
                    chat_id: Union[int, str] = self.valid_link_cache[link]
                else:
                    target_meta: Union[dict, None] = await parse_link(
                        client=self.client,
                        link=link
                    )
                    chat_id: Union[int, str] = target_meta.get('chat_id')
                    target_chat = await get_chat_with_notify(
                        user_client=self.client,
                        chat_id=chat_id
                    )
                    if not target_chat:
                        raise ValueError
                    # 缓存目标频道标题,让上传记录也能显示"标题(ID)"而非裸ID。
                    ChatInfo.add(chat=target_chat, chat_id=chat_id)
                    self.valid_link_cache[link] = chat_id
            else:
                chat_id: Union[int, str] = link
        else:
            chat_id: Union[int, str] = link
        file_path = upload_task.file_path
        file_size: int = os.path.getsize(file_path)
        upload_task.chat_id = chat_id
        if not is_allow_upload(file_size, self.is_premium):
            upload_task.error_msg = _(
                'Upload size exceeds the limit (2000MiB for regular users, 4000MiB for premium users)')
            upload_task.status = UploadStatus.FAILURE
            return None
        elif file_size == 0:
            upload_task.error_msg = _('Upload file size is 0')
            upload_task.status = UploadStatus.FAILURE
            return None

        retry = 0
        reset = 0
        # 锁定本次上传的重试上限,运行中修改配置不应让正在重试的任务按新上限被判死。
        max_retry = self.max_upload_retries
        while retry < max_retry:
            try:
                await self.add_upload_task(
                    upload_task=upload_task
                )
                return None
            except FilePartMissing as e:
                missing_part = getattr(e, 'value')
                console.log(
                    _('[Upload missing part]:{part},[Status]:Uploading.').format(part=missing_part))
                fp = upload_task.file_part
                if missing_part in fp:
                    fp.remove(missing_part)
                continue
            except FilePartLengthInvalid as e:
                # 复用了历史会话的分片缓存,但服务器端已不存在这些分片,最终上报分片长度无效,需要丢弃缓存并换用新的file_id重传全部分片。
                if reset >= max_retry:
                    upload_task.error_msg = str(e)
                    upload_task.status = UploadStatus.FAILURE
                    return None
                reset += 1
                upload_task.reset_upload(file_id=self.client.rnd_id())
                console.log(
                    _('「📤Upload task」[Resume]:"{file}",[Retry times]:{retry}/{max_retry},[Reason]:"{error}"').format(
                        file=file_path,
                        retry=reset,
                        max_retry=max_retry,
                        error=e
                    )
                )
                continue
            except (ChatAdminRequired, ChannelPrivate_400, ChannelPrivate_406) as e:
                upload_task.error_msg = str(e)
                upload_task.status = UploadStatus.FAILURE
                return None
            except Exception as e:
                console.log(
                    _('「📤Upload task」[Re-upload]:"{file}",[Retry times]:{retry}/{max_retry},[Reason]:"{error}"').format(
                        file=file_path,
                        retry=retry + 1,
                        max_retry=max_retry,
                        error=e
                    )
                )
                retry += 1  # 只有非FilePartMissing异常才递增重试计数。
                if retry == max_retry:
                    upload_task.error_msg = str(e)
                    upload_task.status = UploadStatus.FAILURE
