# coding=UTF-8
# Author:Gentlesprite
# Software:PyCharm
# File:auth_user.py
import pyrogram
from pyrogram.types.messages_and_media import ReplyParameters

from trmd.language import _


class AuthUser:
    async def auth_user(
            self,
            client: pyrogram.Client,
            message: pyrogram.types.Message
    ) -> None:
        """热添加或热移除授权用户,支持用户ID或@用户名。"""
        # /auth仅root可用:管理员(由root创建)使用直接提示不可用。
        if not self.root or message.from_user.id != self.root[0]:
            await client.send_message(
                chat_id=message.from_user.id,
                reply_parameters=ReplyParameters(message_id=message.id),
                text=_('⛔This command is only available to 「root」.')
            )
            return None
        text: str = message.text
        args: list = text.split()
        if len(args) == 1:
            # 无参数时展示授权管理选项面板(先给按钮,点'查看授权列表'才展示列表)。
            await self.show_auth_menu(client=client, message=message)
            return None
        await self.add_authorized_user(client=client, message=message, target=args[1])
