# coding=UTF-8
# Author:Gentlesprite
# Software:PyCharm
# File:handle_auth_input.py
import pyrogram
from pyrogram.types.bots_and_keyboards import CallbackQuery


class HandleAuthInput:
    async def handle_auth_input(
            self,
            chat_id,
            callback_query: CallbackQuery,
            _client: pyrogram.Client,
            message: pyrogram.types.Message
    ) -> None:
        """处理root在输入模式下发送的待授权用户ID或@用户名。"""
        # 仅root可授权,且只接收发起者自己的输入。
        if not self.root or message.from_user.id != self.root[0] or message.from_user.id != chat_id:
            self.add_auth_mode_handler(chat_id=chat_id, callback_query=callback_query, enable=False)
            return None
        # 处理结果直接编辑"🔐授权用户管理"这条消息(由 add_authorized_user 完成),避免重复提示。
        await self.add_authorized_user(
            client=self.bot,
            message=message,
            target=message.text.strip(),
            edit_message=callback_query.message
        )
        # 处理完毕关闭输入模式。
        self.add_auth_mode_handler(chat_id=chat_id, callback_query=callback_query, enable=False)
