# coding=UTF-8
# Author:Gentlesprite
# Software:PyCharm
# File:handle_command_input.py
import os
import copy

import pyrogram
from pyrogram.types.messages_and_media import ReplyParameters
from pyrogram.types.bots_and_keyboards import CallbackQuery

from trmd.language import _
from trmd.enums import (
    BotCommandText,
    BotStepKeyword
)


class HandleCommandInput:
    async def handle_command_input(
            self,
            chat_id,
            callback_query: CallbackQuery,
            command: str,
            _client: pyrogram.Client,
            message: pyrogram.types.Message
    ) -> None:
        """多步引导:按命令定义的步骤收集用户输入,收集完成后组装命令交给既有流程。"""
        pending = self.pending_tasks.get(chat_id)
        if not pending:
            self.add_command_mode_handler(
                chat_id=chat_id, callback_query=callback_query, command=command, enable=False)
            return None
        # 以pending中记录的最新命令为准进行路由,而非handler绑定时的旧命令参数,防止残留handler误创建任务。
        command = pending['command']
        steps = self.COMMAND_STEPS.get(command, ())
        if not steps:
            self.add_command_mode_handler(
                chat_id=chat_id, callback_query=callback_query, command=command, enable=False)
            return None
        step_idx = pending['step']
        field = steps[step_idx][0]
        text: str = message.text.strip()
        # 按字段类型校验用户输入,不合法则要求重新输入当前步骤。
        if field in (BotStepKeyword.LINK, BotStepKeyword.ORIGIN, BotStepKeyword.TARGET):
            valid_http = text.startswith('http')
            # download_chat的链接字段,forward/listen_forward的源字段,以及forward/listen_forward/upload/upload_r的目标字段,额外支持me/self,指代已登录账号本身(收藏等)。
            valid_me = (text in ('me', 'self') and (
                    (field == BotStepKeyword.LINK and command == BotCommandText.DOWNLOAD_CHAT[0])
                    or (field == BotStepKeyword.ORIGIN and command in (
                BotCommandText.FORWARD[0],
                BotCommandText.LISTEN_FORWARD[0]
            ))
                    or (field == BotStepKeyword.TARGET and command in (
                BotCommandText.FORWARD[0],
                BotCommandText.LISTEN_FORWARD[0],
                BotCommandText.UPLOAD[0],
                BotCommandText.UPLOAD_R[0]
            ))))
            if not (valid_http or valid_me):
                await _client.send_message(
                    chat_id=message.from_user.id,
                    reply_parameters=ReplyParameters(message_id=message.id),
                    text=_('❌Please enter a valid link and send it again.'),
                    link_preview_options=self.LINK_PREVIEW_OPTIONS
                )
                return None
        elif field == BotStepKeyword.PATH:
            if not os.path.exists(text):
                await _client.send_message(
                    chat_id=message.from_user.id,
                    reply_parameters=ReplyParameters(message_id=message.id),
                    text=_('❌Please enter a valid path and send it again.'),
                    link_preview_options=self.LINK_PREVIEW_OPTIONS
                )
                return None
        elif field in ('start_id', 'end_id'):
            if not text.isdigit():
                await _client.send_message(
                    chat_id=message.from_user.id,
                    reply_parameters=ReplyParameters(message_id=message.id),
                    text=_('❌Please enter a numeric ID and send it again.'),
                    link_preview_options=self.LINK_PREVIEW_OPTIONS
                )
                return None
        pending['data'][field] = str(text)
        pending['step'] += 1
        # 还有后续步骤,防group=0的链接/错误handler干扰后,发送下一步提示并继续等待。
        if pending['step'] < len(steps):
            self.command_processed.add(message.id)
            next_hint = steps[pending['step']][1]
            await _client.send_message(
                chat_id=message.from_user.id,
                reply_parameters=ReplyParameters(message_id=message.id),
                text=next_hint,
                reply_markup=pyrogram.types.ForceReply(),
                link_preview_options=self.LINK_PREVIEW_OPTIONS
            )
            return None
        # 所有步骤收集完成,组装命令交给既有流程,并防group=0重复触发。
        data = pending['data']
        if command == BotCommandText.DOWNLOAD[0]:
            await self.get_download_link_from_bot(client=_client, message=message)
        elif command == BotCommandText.DOWNLOAD_CHAT[0]:
            new_message = copy.copy(message)
            new_message.text = f'/{BotCommandText.DOWNLOAD_CHAT[0]} {data[BotStepKeyword.LINK]}'
            await self.get_download_chat_link_from_bot(client=self.bot, message=new_message)
        elif command in (BotCommandText.UPLOAD[0], BotCommandText.UPLOAD_R[0]):
            cmd = f'/{BotCommandText.UPLOAD[0]}' if command == BotCommandText.UPLOAD[
                0] else f'/{BotCommandText.UPLOAD_R[0]}'
            new_message = copy.copy(message)
            new_message.text = f'{cmd} {data[BotStepKeyword.PATH]} {data[BotStepKeyword.TARGET]}'
            await self.get_upload_link_from_bot(client=self.bot, message=new_message)
        elif command == BotCommandText.FORWARD[0]:
            if not await self.check_download_range(
                    start_id=int(data[BotStepKeyword.START_ID]),
                    end_id=int(data[BotStepKeyword.END_ID]),
                    client=_client,
                    message=message):
                self.command_processed.add(message.id)
                pending['step'] -= 1
                await _client.send_message(
                    chat_id=message.from_user.id,
                    reply_parameters=ReplyParameters(message_id=message.id),
                    text=steps[pending['step']][1],
                    reply_markup=pyrogram.types.ForceReply(),
                    link_preview_options=self.LINK_PREVIEW_OPTIONS
                )
                return None
            new_message = copy.copy(message)
            new_message.text = f'/{BotCommandText.FORWARD[0]} {data[BotStepKeyword.ORIGIN]} {data[BotStepKeyword.TARGET]} {data[BotStepKeyword.START_ID]} {data[BotStepKeyword.END_ID]}'
            await self.get_forward_link_from_bot(client=self.bot, message=new_message)
        elif command == BotCommandText.LISTEN_DOWNLOAD[0]:
            new_message = copy.copy(message)
            new_message.text = f'/{BotCommandText.LISTEN_DOWNLOAD[0]} {data[BotStepKeyword.ORIGIN]}'
            await self.on_listen(client=self.bot, message=new_message)
        elif command == BotCommandText.LISTEN_FORWARD[0]:
            new_message = copy.copy(message)
            new_message.text = f'/{BotCommandText.LISTEN_FORWARD[0]} {data[BotStepKeyword.ORIGIN]} {data[BotStepKeyword.TARGET]}'
            await self.on_listen(client=self.bot, message=new_message)
        self.command_processed.add(message.id)
        self.add_command_mode_handler(
            chat_id=chat_id, callback_query=callback_query, command=command, enable=False)
        self.pending_tasks.pop(chat_id, None)
