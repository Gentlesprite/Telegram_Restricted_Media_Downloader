# coding=UTF-8
# Author:Gentlesprite
# Software:PyCharm
# File:start_bot.py
import pyrogram

from pyrogram.handlers import (
    MessageHandler,
    CallbackQueryHandler
)
from pyrogram.errors.exceptions.bad_request_400 import AccessTokenInvalid

from trmd import log
from trmd.language import _
from trmd.parser import PARSE_ARGS
from trmd.utils import is_production_environment
from trmd.enums import (
    BotButton,
    BotCommandText,
    BotCallbackText
)


class StartBot:
    async def start_bot(
            self,
            user_client_obj: pyrogram.Client,
            bot_client_obj: pyrogram.Client
    ) -> str:
        """启动机器人。"""
        try:
            self.bot = bot_client_obj
            self.user = user_client_obj
            root = await self.user.get_me()
            self.root.append(root.id)
            # 将全局配置中的授权用户一并纳入,使其也能操作机器人。
            self.root.extend(
                uid for uid in self.gc.authorized_users
                if isinstance(uid, int) and uid != root.id
            )
            # 基于授权列表(self.root)构建自定义过滤器,实时读取以支持热添加/热移除。
            self.auth_filter = pyrogram.filters.create(
                self.authorized_filter,
                name='AuthorizedUser',
                authorized_ids=self.root
            )
            await bot_client_obj.start()
            await self.bot.set_bot_commands(self.COMMANDS)
            bot = await self.bot.get_me()
            bot_username = getattr(bot, 'username', None)

            self.bot.add_handler(
                MessageHandler(
                    self.start,
                    filters=pyrogram.filters.command(['start']) & self.auth_filter
                )
            )
            self.bot.add_handler(
                MessageHandler(
                    self.help,
                    filters=pyrogram.filters.command([BotCommandText.HELP[0]]) & self.auth_filter
                )
            )
            self.bot.add_handler(
                MessageHandler(
                    self.get_download_link_from_bot,
                    filters=pyrogram.filters.command([BotCommandText.DOWNLOAD[0]]) & self.auth_filter
                )
            )
            self.bot.add_handler(
                MessageHandler(
                    self.get_download_chat_link_from_bot,
                    filters=pyrogram.filters.command([BotCommandText.DOWNLOAD_CHAT[0]]) & self.auth_filter
                )
            )
            self.bot.add_handler(
                MessageHandler(
                    self.get_upload_link_from_bot,
                    filters=pyrogram.filters.command([BotCommandText.UPLOAD[0]]) & self.auth_filter
                )
            )
            self.bot.add_handler(
                MessageHandler(
                    self.get_upload_link_from_bot,
                    filters=pyrogram.filters.command([BotCommandText.UPLOAD_R[0]]) & self.auth_filter
                )
            )
            self.bot.add_handler(
                MessageHandler(
                    self.table,
                    filters=pyrogram.filters.command([BotCommandText.TABLE[0]]) & self.auth_filter
                )
            )
            self.bot.add_handler(
                MessageHandler(
                    self.get_forward_link_from_bot,
                    filters=pyrogram.filters.command([BotCommandText.FORWARD[0]]) & self.auth_filter
                )
            )
            self.bot.add_handler(
                MessageHandler(
                    self.exit,
                    filters=pyrogram.filters.command([BotCommandText.EXIT[0]]) & self.auth_filter
                )
            )
            self.bot.add_handler(
                MessageHandler(
                    self.on_listen,
                    filters=pyrogram.filters.command(
                        [BotCommandText.LISTEN_DOWNLOAD[0], BotCommandText.LISTEN_FORWARD[0]]) & self.auth_filter
                )
            )
            self.bot.add_handler(
                MessageHandler(
                    self.listen_info,
                    filters=pyrogram.filters.command([BotCommandText.LISTEN_INFO[0]]) & self.auth_filter
                )
            )
            self.bot.add_handler(
                MessageHandler(
                    self.auth_user,
                    filters=pyrogram.filters.command([BotCommandText.AUTH[0]]) & self.auth_filter
                )
            )
            self.bot.add_handler(
                MessageHandler(
                    self.get_download_link_from_bot,
                    # 命令输入模式期间,该chat的链接只交给command_handler引导,避免与下载handler重复触发。
                    filters=pyrogram.filters.regex(r'^https://t.me.*') & self.auth_filter & (  # noqa.
                        lambda client, m: m.chat.id not in self.pending_tasks
                    )
                )
            )
            self.user.add_handler(
                MessageHandler(
                    self.handle_forwarded_media,
                    filters=self.auth_filter & pyrogram.filters.forwarded & pyrogram.filters.chat(
                        bot_username) & (
                                    pyrogram.filters.video
                                    | pyrogram.filters.photo
                                    | pyrogram.filters.audio
                                    | pyrogram.filters.voice
                                    | pyrogram.filters.animation
                                    | pyrogram.filters.document
                                    | pyrogram.filters.video_note
                            )
                )
            )
            self.bot.add_handler(
                CallbackQueryHandler(
                    self.callback_data,
                    filters=self.auth_filter
                )
            )
            self.bot.add_handler(
                MessageHandler(
                    self.process_error_message,
                    filters=self.auth_filter & ~(
                            pyrogram.filters.video
                            | pyrogram.filters.photo
                            | pyrogram.filters.audio
                            | pyrogram.filters.voice
                            | pyrogram.filters.animation
                            | pyrogram.filters.document
                            | pyrogram.filters.video_note
                    ) & (  # noqa.
                                lambda client, m: m.chat.id not in self.pending_tasks
                            )
                )
            )
            self.is_bot_running: bool = True
            None if getattr(PARSE_ARGS, 'test', False) and is_production_environment() else await self.send_message_to_bot(text='/start')  # @formatter:off
            return _('🤖「Bot」started successfully ({bot_notice_state}).').format(
                bot_notice_state=BotButton.CLOSE_NOTICE if self.gc.config.get(
                    BotCallbackText.NOTICE) else BotButton.OPEN_NOTICE
            )
        except AccessTokenInvalid as e:
            self.is_bot_running: bool = False
            log.error(_('Bot failed to start, wrong bot_token due to "{error}"').format(
                error=e
            ))
            return _('🤖 「bot」 failed to start, wrong 「bot_token」 due to "{error}"').format(
                error=e
            )
        except Exception as e:
            self.is_bot_running: bool = False
            log.error(_('Bot failed to start due to "{error}"').format(error=e))
            return _('🤖 「bot」 failed to start due to "{error}"').format(error=e)
