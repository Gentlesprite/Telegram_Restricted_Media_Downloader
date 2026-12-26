# coding=UTF-8
# Author:Gentlesprite
# Software:PyCharm
# File:auth_user.py
import pyrogram
from pyrogram.errors.exceptions.bad_request_400 import MessageNotModified

from trmd import log
from trmd.language import _
from trmd.utils import rich_text
from trmd.handlers.callback_context import CallbackContext
from trmd.handlers.callback_handler import CallbackHandler
from trmd.enums import BotCallbackText


class AuthUserHandler(CallbackHandler):
    prefixes = (BotCallbackText.REMOVE_AUTH_USER,)

    async def handle(self, ctx: CallbackContext) -> None:
        bot = ctx.downloader
        query = ctx.query
        uid = int(ctx.data.split('_')[-1])
        if uid not in bot.gc.authorized_users:
            try:
                await query.message.edit_text(
                    rich_message=pyrogram.types.InputRichMessage(
                        blocks=[
                            pyrogram.types.InputRichBlockSectionHeading(
                                text=rich_text(_('User `{uid}` is no longer authorized.').format(uid=uid)),
                                size=3
                            ),
                            *bot.menu_keyboard('auth')
                        ],
                        skip_entity_detection=True
                    )
                )
            except MessageNotModified:
                pass
            return None
        # 热移除:实时从过滤器与配置中剔除,并持久化。
        bot.gc.authorized_users.remove(uid)
        root_id = bot.root[0] if bot.root else None
        if uid != root_id and uid in bot.root:
            bot.root.remove(uid)
        bot.gc.config['authorized_users'] = bot.gc.authorized_users
        bot.gc.save_config(bot.gc.config)
        p = _('Removed authorized user: "{uid}".').format(uid=uid)
        # 移除结果直接显示在text中,并复位为授权用户菜单(添加/移除、查看、返回)。
        try:
            await query.message.edit_text(
                rich_message=pyrogram.types.InputRichMessage(
                    blocks=[
                        pyrogram.types.InputRichBlockSectionHeading(
                            text=rich_text(_('✅User `{uid}` authorization removed.').format(uid=uid)),
                            size=3
                        ),
                        *bot.menu_keyboard('auth')
                    ],
                    skip_entity_detection=True
                )
            )
        except MessageNotModified:
            pass
        log.info(_('{prefix}Current authorized users: "{users}".').format(prefix=p, users=bot.gc.authorized_users))
