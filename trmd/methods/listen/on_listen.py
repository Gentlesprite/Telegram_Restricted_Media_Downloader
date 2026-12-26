# coding=UTF-8
# Author:Gentlesprite
# Software:PyCharm
# File:on_listen.py
from typing import (
    Union,
    Callable
)

import pyrogram
from pyrogram.handlers import MessageHandler
from pyrogram.types.messages_and_media import ReplyParameters
from pyrogram.errors.exceptions.bad_request_400 import PeerIdInvalid

from trmd import (
    log,
    console
)
from trmd.language import _
from trmd.methods.bot.base import BotBase
from trmd.notice import NoticeHub
from trmd.utils import (
    rich_text,
    safe_message,
    parse_link,
    extract_message_text,
    extract_topic_id_from_link,
    ListenTopicFilter
)
from trmd.enums import (
    BotButton,
    BotCallbackText
)


class OnListen:
    async def on_listen(
            self,
            client: pyrogram.Client,
            message: pyrogram.types.Message
    ):
        meta: Union[dict, None] = await super().on_listen(client, message)
        if meta is None:
            return None

        async def add_listen_chat(_link: str, _listen_chat: dict, _callback: Callable) -> bool:
            if _link not in _listen_chat:
                chat = None
                try:
                    chat = await self.user.get_chat(_link.split()[0])
                    if chat.is_forum:
                        raise PeerIdInvalid
                    handler = MessageHandler(_callback, filters=pyrogram.filters.chat(chat.id))
                    _listen_chat[_link] = handler
                    self.user.add_handler(handler)
                    return True
                except PeerIdInvalid:
                    try:
                        link_meta: list = _link.split()
                        link_length: int = len(link_meta)
                        if link_length >= 1:  # v1.6.7 修复内部函数add_listen_chat中,抛出PeerIdInvalid后,在获取链接时抛出ValueError错误。
                            l_link = link_meta[0]
                        else:
                            return False
                        m: dict = await parse_link(client=self.client, link=l_link)
                        topic_id = extract_topic_id_from_link(l_link, chat.is_forum if chat is not None else False)
                        chat_id = m.get('chat_id')
                        if topic_id:
                            filters = pyrogram.filters.chat(chat_id) & ListenTopicFilter(topic_id)
                        else:
                            filters = pyrogram.filters.chat(chat_id)
                        handler = MessageHandler(
                            _callback,
                            filters=filters
                        )
                        _listen_chat[_link] = handler
                        self.user.add_handler(handler)
                        return True
                    except ValueError as e:
                        await client.send_message(
                            chat_id=message.from_user.id,
                            reply_parameters=ReplyParameters(message_id=message.id),
                            link_preview_options=BotBase.LINK_PREVIEW_OPTIONS,
                            text=_('Error reading channel "{link}" due to "{error}"').format(
                                link=_link,
                                error=e
                            )
                        )
                        log.error(_('Failed to resolve channel "{link}" due to "{error}"').format(
                            link=_link, error=e))
                        return False
                except Exception as e:
                    await client.send_message(
                        chat_id=message.from_user.id,
                        reply_parameters=ReplyParameters(message_id=message.id),
                        link_preview_options=BotBase.LINK_PREVIEW_OPTIONS,
                        text=_('⚠️Unable to read\n`{link}`\n(see the terminal for details)').format(link=_link)
                    )
                    log.error(_('Error reading channel "{link}" due to "{error}"').format(
                        link=_link,
                        error=e
                    ))
                    return False
            else:
                text: str = f'{command} {_link}'
                from_web: bool = text in self.web_remove_listen
                if from_web:
                    self.web_remove_listen.discard(text)
                await self.cancel_listen(client, message, _link, command, from_web=from_web)
                return False

        links: list = meta.get('links')
        command: str = meta.get('command')
        if command == '/listen_download':
            last_message: Union[pyrogram.types.Message, None] = None
            for link in links:
                if await add_listen_chat(link, self.listen_download_chat, self.listen_download):
                    # 记录监听创建者,后续该监听触发的下载与通知都回到此人。
                    self.listen_download_owner[link] = message.from_user.id
                    # 登记创建者显示名,网页面板的「通知」板块据此展示"谁创建的任务"。
                    NoticeHub.add_owner(owner=message.from_user.id, user=message.from_user)
                    _meta = await parse_link(client=self.client, link=link)
                    if isinstance(_meta, dict) and _meta.get('chat_id') is not None:
                        self.listen_download_chat_owner[_meta.get('chat_id')] = message.from_user.id
                    if not last_message:
                        last_message: Union[pyrogram.types.Message, str, None] = await client.send_message(
                            chat_id=message.from_user.id,
                            reply_parameters=ReplyParameters(message_id=message.id),
                            link_preview_options=BotBase.LINK_PREVIEW_OPTIONS,
                            text=_('✅Added `listen-and-download` channel:\n'))
                    last_message: Union[pyrogram.types.Message, None] = await self.safe_edit_message(
                        client=client,
                        message=message,
                        last_message_id=last_message.id,
                        text=safe_message(f'{extract_message_text(last_message)}\n{link}'),
                        entities=last_message.entities,
                        button_blocks=[
                            pyrogram.types.InputRichBlockButtons(buttons=[
                                pyrogram.types.RichMessageButton(
                                    BotButton.LOOKUP_LISTEN_INFO,
                                    callback_data=BotCallbackText.LOOKUP_LISTEN_INFO
                                )
                            ])
                        ]
                    )
                    p = _('Listen-and-download added, channel link: "{link}".').format(link=link)
                    console.log(p, style='#FF4689')
                    log.info(_('{prefix}Current listen download info: "{info}".').format(
                        prefix=p, info=list(self.listen_download_chat)))
        elif command == '/listen_forward':
            listen_link, target_link = links
            if await add_listen_chat(f'{listen_link} {target_link}', self.listen_forward_chat, self.listen_forward):
                # 记录监听转发的创建者,后续该监听触发的转发与通知都回到此人。
                self.listen_forward_owner[f'{listen_link} {target_link}'] = message.from_user.id
                # 登记创建者显示名,网页面板的「通知」板块据此展示"谁创建的任务"。
                NoticeHub.add_owner(owner=message.from_user.id, user=message.from_user)
                await client.send_rich_message(
                    chat_id=message.from_user.id,
                    reply_parameters=ReplyParameters(message_id=message.id),
                    rich_message=pyrogram.types.InputRichMessage(
                        blocks=[
                            pyrogram.types.InputRichBlockParagraph(text=rich_text(_(
                                '✅Added `listen-and-forward` channel:\n{listen_link} ➡️ {target_link}'
                            ).format(
                                listen_link=listen_link,
                                target_link=target_link
                            ))),
                            pyrogram.types.InputRichBlockButtons(buttons=[
                                pyrogram.types.RichMessageButton(
                                    BotButton.LOOKUP_LISTEN_INFO,
                                    callback_data=BotCallbackText.LOOKUP_LISTEN_INFO
                                )
                            ])
                        ],
                        skip_entity_detection=True
                    )
                )
                p = _('Added listen-and-forward, rule: "{origin} -> {target}".').format(
                    origin=listen_link,
                    target=target_link
                )
                console.log(p, style='#FF4689')
                log.info(_('{prefix}Current listen-and-forward info: "{info}".').format(
                    prefix=p,
                    info=list(self.listen_forward_chat)
                ))
