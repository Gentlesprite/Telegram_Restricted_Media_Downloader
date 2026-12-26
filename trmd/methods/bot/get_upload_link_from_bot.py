# coding=UTF-8
# Author:Gentlesprite
# Software:PyCharm
# File:get_upload_link_from_bot.py
import os
import copy
import asyncio

import pyrogram
from pyrogram.types.messages_and_media import ReplyParameters

from trmd import log
from trmd.language import _
from trmd.notice import NoticeHub
from trmd.path_tool import safe_scan_directory_file
from trmd.stdio import MetaData
from trmd.types import UploadTask
from trmd.utils import (
    get_valid_chat_id,
    is_allow_upload
)
from trmd.enums import (
    UploadStatus,
    BotCommandText
)


class GetUploadLinkFromBot:
    async def get_upload_link_from_bot(
            self,
            client: pyrogram.Client,
            message: pyrogram.types.Message,
            delete: bool = False,
            save_directory: str = None,
            recursion: bool = False,
            valid_link_cache: dict = None
    ):
        if not recursion:
            valid_link_cache = {}

        text: str = message.text
        if text == '/upload' or text == '/upload_r':
            command = BotCommandText.UPLOAD[0] if text == '/upload' else BotCommandText.UPLOAD_R[0]
            await self.start_command_guide(message=message, command=command)
            return None

        if text.startswith('/upload '):
            remaining_text = text[len('/upload '):].strip()
            command = '/upload'
        elif text.startswith('/upload_r '):
            remaining_text = text[len('/upload_r '):].strip()
            command = '/upload_r'
        else:
            return None

        parts = remaining_text.rsplit(maxsplit=1)

        if len(parts) == 2:
            file_path = parts[0]  # 文件名部分（可能包含空格）。
            target_link = parts[1]  # URL部分。
            if not recursion:
                if target_link not in valid_link_cache:
                    valid_link_cache[target_link] = await get_valid_chat_id(
                        link=target_link,
                        user_client=self.user,
                        bot_client=self.bot,
                        bot_message=message,
                        error_msg=_('⬇️Target channel does not exist\n{target_link}').format(target_link=target_link)
                    )
                if not valid_link_cache[target_link]:
                    return None
            if os.path.isdir(file_path):
                upload_folder = []
                if command == f'/{BotCommandText.UPLOAD_R[0]}':
                    upload_files = [os.path.join(root, filename) for root, dirs, files in os.walk(file_path) for
                                    filename in files]
                else:
                    upload_files = safe_scan_directory_file(file_path)
                for file_name in upload_files:
                    new_message = copy.copy(message)
                    new_message.text = f'/{BotCommandText.UPLOAD[0]} {os.path.join(file_path, file_name)} {target_link}'
                    upload_folder.append(
                        self.get_upload_link_from_bot(
                            client=client,
                            message=new_message,
                            delete=delete,
                            save_directory=save_directory,
                            recursion=True,
                            valid_link_cache=valid_link_cache
                        )
                    )
                if upload_folder:
                    await client.send_message(
                        chat_id=message.from_user.id,
                        reply_parameters=ReplyParameters(message_id=message.id),
                        text=_('📤Upload task created, please wait\n`{file_path}`').format(file_path=file_path),
                        link_preview_options=self.LINK_PREVIEW_OPTIONS
                    )
                    await asyncio.gather(*upload_folder)
                else:
                    await client.send_message(
                        chat_id=message.from_user.id,
                        reply_parameters=ReplyParameters(message_id=message.id),
                        text=_('⚠️Folder is empty\n`{file_path}`').format(file_path=file_path),
                        link_preview_options=self.LINK_PREVIEW_OPTIONS
                    )
                return None
            if not os.path.isfile(file_path):
                log.error(_('Upload failed due to missing file: "{file_path}".').format(
                    file_path=file_path
                ))
                await client.send_message(
                    chat_id=message.from_user.id,
                    reply_parameters=ReplyParameters(message_id=message.id),
                    text=_('⚠️Upload file does not exist\n`{file_path}`').format(file_path=file_path),
                    link_preview_options=self.LINK_PREVIEW_OPTIONS
                )
                return None
            file_size = os.path.getsize(file_path)
            if file_size == 0:
                await client.send_message(
                    chat_id=message.from_user.id,
                    reply_parameters=ReplyParameters(message_id=message.id),
                    text=_('⚠️Upload file size is 0\n`{file_path}`').format(file_path=file_path),
                    link_preview_options=self.LINK_PREVIEW_OPTIONS
                )

            if not is_allow_upload(file_size=file_size, is_premium=self.user.me.is_premium):
                format_file_size: str = MetaData.suitable_units_display(file_size, unit='MiB', mebibyte=True)
                await client.send_message(
                    chat_id=message.from_user.id,
                    reply_parameters=ReplyParameters(message_id=message.id),
                    text=_(
                        '⚠️Upload size exceeds the limit ({format_file_size})\n`{file_path}`\n(2000MiB for regular users, 4000MiB for premium users)').format(
                        format_file_size=format_file_size,
                        file_path=file_path
                    ),
                    link_preview_options=self.LINK_PREVIEW_OPTIONS
                )
            if not recursion:
                await client.send_message(
                    chat_id=message.from_user.id,
                    reply_parameters=ReplyParameters(message_id=message.id),
                    text=_('📤Upload task created, please wait\n`{file_path}`').format(file_path=file_path),
                    link_preview_options=self.LINK_PREVIEW_OPTIONS
                )
            log.info(_('Uploading file: "{file_path}", target channel: "{target_link}".').format(
                file_path=file_path,
                target_link=target_link
            ))
            # 登记上传任务创建者,上传完成或失败的通知在网页面板显示"谁创建的任务"。
            NoticeHub.add_owner(owner=message.from_user.id, user=message.from_user)
            if target_link.startswith('https://t.me/') or target_link in ('me', 'self'):  # 验证目标链接格式。
                return {
                    'target_link': target_link,
                    'valid_link_cache': valid_link_cache,
                    'upload_task': UploadTask(
                        chat_id=None,
                        file_path=file_path,
                        file_id=self.user.rnd_id(),
                        file_size=os.path.getsize(file_path),
                        file_part=[],
                        status=UploadStatus.PENDING,
                        owner=message.from_user.id
                    )
                }
        if not recursion:
            await self.help(client, message)
            await client.send_message(
                chat_id=message.from_user.id,
                reply_parameters=ReplyParameters(message_id=message.id),
                text=_('❌Command error.\nPlease check the help and retry.'),
                link_preview_options=self.LINK_PREVIEW_OPTIONS
            )
            return None
