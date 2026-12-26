# coding=UTF-8
# Author:Gentlesprite
# Software:PyCharm
# File:add_authorized_user.py
from typing import Union

import pyrogram
from pyrogram.errors.exceptions.bad_request_400 import MessageNotModified
from pyrogram.types.messages_and_media import ReplyParameters

from trmd import log
from trmd.language import _
from trmd.utils import rich_text
from trmd.enums import (
    BotButton,
    BotCallbackText
)


class AddAuthorizedUser:
    async def add_authorized_user(
            self,
            client: pyrogram.Client,
            message: pyrogram.types.Message,
            target: str,
            edit_message: Union[pyrogram.types.Message, None] = None
    ) -> None:
        """解析用户ID或@用户名并热添加为授权用户(仅root可调用,此处不校验root)。

        edit_message 非空时(输入模式),结果直接编辑该消息而非另发一条,避免重复提示。
        """
        auth_blocks = self.menu_keyboard('auth')
        # 统一通过 pyrogram 校验用户是否存在,支持用户ID或@用户名。
        target = target.lstrip('@')

        async def _respond(text: str, button_blocks: list = None):
            blocks = [pyrogram.types.InputRichBlockParagraph(text=rich_text(text))]
            if button_blocks:
                blocks.extend(button_blocks)
            rich_message = pyrogram.types.InputRichMessage(
                blocks=blocks,
                skip_entity_detection=True
            )
            if edit_message is not None:
                try:
                    await edit_message.edit_text(rich_message=rich_message)
                except MessageNotModified:
                    pass
            else:
                await client.send_rich_message(
                    chat_id=message.from_user.id,
                    reply_parameters=ReplyParameters(message_id=message.id),
                    rich_message=rich_message
                )

        try:
            uid = (await self.user.get_users(
                int(target) if target.isdigit() else target
            )).id
        except Exception as e:
            await _respond(
                text=_('❌Unable to resolve user "{target}" due to "{error}"').format(
                    target=target,
                    error=e
                ),
                button_blocks=auth_blocks if edit_message is not None else None
            )
            return None
        if uid is None:
            return None
        # root用户本身就拥有全部权限,无需重复授权。
        if self.root and uid == self.root[0]:
            await _respond(
                text=_('👑This user is 「root」 and already has full permissions.'),
                button_blocks=auth_blocks if edit_message is not None else None
            )
            return None
        # 已存在则展示移除按钮,不再重复添加。
        if uid in self.gc.authorized_users:
            await _respond(
                text=_('👥User `{uid}` is already authorized. Remove?').format(uid=uid),
                button_blocks=[pyrogram.types.InputRichBlockButtons(buttons=[
                    pyrogram.types.RichMessageButton(
                        text=BotButton.REMOVE_AUTH,
                        callback_data=f'{BotCallbackText.REMOVE_AUTH_USER}_{uid}'
                    ),
                    pyrogram.types.RichMessageButton(
                        text=BotButton.LOOKUP_AUTH_INFO,
                        callback_data=BotCallbackText.LOOKUP_AUTH_INFO
                    )
                ])]
            )
            return None
        # 热添加授权用户:实时写入过滤器并持久化到全局配置。
        self.gc.authorized_users.append(uid)
        self.root.append(uid)
        self.gc.config['authorized_users'] = self.gc.authorized_users
        self.gc.save_config(self.gc.config)
        await _respond(
            text=_('✅Added authorized user 「ID」:\n`{uid}`').format(uid=uid),
            button_blocks=auth_blocks
        )
        log.info(_('Added authorized user: "{uid}", current authorized users: "{users}".').format(
            uid=uid,
            users=self.gc.authorized_users
        ))
