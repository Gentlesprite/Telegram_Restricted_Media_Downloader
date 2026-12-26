# coding=UTF-8
# Author:Gentlesprite
# Software:PyCharm
# File:get_download_chat_link_from_bot.py
import asyncio

import pyrogram
from pyrogram.errors import (
    RPCError,
    FloodWait,
    FloodPremiumWait
)
from pyrogram.types.messages_and_media import ReplyParameters

from trmd import log
from trmd.language import _
from trmd.stdio import ConnectionStatus
from trmd.utils import (
    rich_text,
    parse_link,
    attach_task,
    normalize_msgid,
    format_limited_text
)
from trmd.enums import (
    DownloadType,
    KeywordFilter,
    BotCommandText,
    DateRangeFilter,
    DownloadTypeFilter
)
from trmd.methods.keyboard.download_chat_filter_button import DownloadChatFilterButton


class GetDownloadChatLinkFromBot:
    async def get_download_chat_link_from_bot(
            self,
            client: pyrogram.Client,
            message: pyrogram.types.Message
    ):
        text: str = message.text
        if text == '/download_chat':
            await self.start_command_guide(message=message, command=BotCommandText.DOWNLOAD_CHAT[0])
            return None
        command = text.split()
        if len(command) != 2:
            await self.help(client, message)
            await client.send_message(
                chat_id=message.from_user.id,
                reply_parameters=ReplyParameters(message_id=message.id),
                text=_('❌Command syntax error.\nPlease check the help and retry.'),
                link_preview_options=self.LINK_PREVIEW_OPTIONS
            )
            return None
        chat_link = command[1]
        try:
            meta = await parse_link(client=self.user, link=chat_link)
        except ValueError:
            meta = None
        if not isinstance(meta, dict):
            await client.send_message(
                chat_id=message.from_user.id,
                reply_parameters=ReplyParameters(message_id=message.id),
                text=_('❌Channel not found'),
                link_preview_options=self.LINK_PREVIEW_OPTIONS
            )
            return None
        chat_id = meta.get('chat_id')
        if not chat_id:
            await client.send_message(
                chat_id=message.from_user.id,
                reply_parameters=ReplyParameters(message_id=message.id),
                text=_('❌Unable to get channel name'),
                link_preview_options=self.LINK_PREVIEW_OPTIONS
            )
            return None
        if chat_id in self.download_chat_filter:
            await client.send_message(
                chat_id=message.from_user.id,
                reply_parameters=ReplyParameters(message_id=message.id),
                text=_('⚠️This channel is already downloading\n{link}').format(link=chat_link),
                link_preview_options=self.LINK_PREVIEW_OPTIONS
            )
            return None
        topic: dict = {}
        while True:
            topic.clear()
            try:
                async for forum_topic in self.user.get_forum_topics(chat_id):
                    topic_name = forum_topic.name or ''
                    topic[f'{forum_topic.id}({topic_name})'] = True
                break
            except (FloodWait, FloodPremiumWait) as e:  # 限流单独处理:走项目既有的限流等待,无限重试而非吞掉。
                amount = e.value
                ConnectionStatus.enter_flood(
                    _('[{user_name}] Too many requests to get topic list, wait {seconds} seconds before continuing.').format(
                        user_name=self.user.name,
                        seconds=amount
                    )
                )
                await asyncio.sleep(amount)
                ConnectionStatus.leave_flood()
                continue
            except (RPCError, AttributeError, ValueError) as e:  # 非话题频道或解析异常按无话题处理,不显示话题按钮。
                topic.clear()
                log.debug(_('"{chat_id}" no topics found, topic buttons not shown due to "{error}"').format(
                    chat_id=chat_id,
                    error=e
                ))
                break
            except Exception as e:
                topic.clear()
                log.info(_('"{chat_id}" no topics found, topic buttons not shown due to "{error}"').format(
                    chat_id=chat_id,
                    error=e
                ))
                break
        log.info(_('"{chat_id}" is a topic channel, showing topic buttons, {count} topics in total.').format(
            chat_id=chat_id,
            count=len(topic)
        )) if topic else None
        self.download_chat_filter[chat_id] = {
            'date_range': DateRangeFilter(),
            'download_type': DownloadTypeFilter(),
            'keyword': KeywordFilter(),
            'comment': False,
            'topic': topic
        }
        self.download_chat_active[message.from_user.id] = chat_id
        log.info(_('"{chat_id}" added to: "{filter}".').format(chat_id=chat_id, filter=self.download_chat_filter))
        format_dtype = ','.join([_(normalize_msgid(str(i))) for i in DownloadType()])
        include_comment = self.download_chat_filter[chat_id]['comment']
        comment: str = _('On') if include_comment else _('Off')
        topic_prompt: str = format_limited_text(
            sorted((topic_key.split('(')[0] for topic_key, status in topic.items() if status), key=int)
            if topic else [], unit=_('topic(s)')
        )
        topic_line: str = _('\n🗂️Included topics: {topic_prompt}').format(
            topic_prompt=topic_prompt
        ) if topic_prompt else ''
        await client.send_rich_message(
            chat_id=message.from_user.id,
            reply_parameters=ReplyParameters(message_id=message.id),
            rich_message=pyrogram.types.InputRichMessage(
                blocks=[
                    pyrogram.types.InputRichBlockParagraph(text=rich_text(_(
                        '💬Download channel:`{chat_id}`\n⏮️Current start date:Earliest\n⏭️Current end date:Latest\n📝Current download types:{format_dtype}\n🔑Current matching keyword:Not set\n👥Include comments:{comment}{topic_line}').format(
                        chat_id=chat_id,
                        format_dtype=format_dtype,
                        comment=comment,
                        topic_line=topic_line
                    )
                    )),
                    *attach_task(
                        DownloadChatFilterButton.download_chat_filter_button(include_comment, bool(topic)), chat_id
                    )
                ],
                skip_entity_detection=True
            )
        )
