# coding=UTF-8
# Author:Gentlesprite
# Software:PyCharm
# File:get_forward_link_from_bot.py
import asyncio

from typing import Union

import pyrogram
from pyrogram.types.messages_and_media import ReplyParameters
from pyrogram.errors.exceptions.forbidden_403 import ChatWriteForbidden
from pyrogram.errors.exceptions.bad_request_400 import (
    UsernameInvalid,
    ChatForwardsRestricted as ChatForwardsRestricted_400
)
from pyrogram.errors.exceptions.not_acceptable_406 import (
    ChatForwardsRestricted as ChatForwardsRestricted_406
)

from trmd import log
from trmd.language import _
from trmd.methods.bot.base import BotBase
from trmd.methods.keyboard import KeyboardMethods
from trmd.notice import NoticeHub
from trmd.utils import (
    rich_text,
    safe_message,
    parse_link,
    get_my_id,
    format_chat_link,
    safe_delete_message,
    get_chat_with_notify
)
from trmd.enums import (
    BotButton,
    BotMessage,
    NoticeType
)


class GetForwardLinkFromBot:
    async def get_forward_link_from_bot(
            self, client: pyrogram.Client,
            message: pyrogram.types.Message
    ) -> Union[dict, None]:
        meta: Union[dict, None] = await super().get_forward_link_from_bot(client, message)
        if meta is None:
            return None
        self.last_client: pyrogram.Client = client
        self.last_message: pyrogram.types.Message = message
        # 谁发起的转发就归属给谁,后续通知与「受限→下载后上传」的反馈都回到此人。
        owner: Union[int, None] = message.from_user.id
        # 登记创建者显示名,网页面板的「通知」板块据此展示"谁创建的任务"。
        NoticeHub.add_owner(owner=owner, user=message.from_user)
        origin_link: str = meta.get('origin_link')
        target_link: str = meta.get('target_link')
        start_id: int = meta.get('message_range')[0]
        end_id: int = meta.get('message_range')[1]
        last_message: Union[pyrogram.types.Message, None] = None
        loading = _('🚛Forwarding messages, please wait...')
        try:
            origin_meta: Union[dict, None] = await parse_link(
                client=self.client,
                link=origin_link
            )
            target_meta: Union[dict, None] = await parse_link(
                client=self.client,
                link=target_link
            )
            if not all([origin_meta, target_meta]):
                raise Exception(_('Invalid origin_link or target_link'))
            origin_chat_id = origin_meta.get('chat_id')
            target_chat_id = target_meta.get('chat_id')
            origin_chat: Union[pyrogram.types.Chat, None] = await get_chat_with_notify(
                user_client=self.client,
                bot_client=client,
                bot_message=message,
                chat_id=origin_chat_id,
                error_msg=_('⬇️Source channel does not exist\n{origin_link}').format(origin_link=origin_link)
            )
            target_chat: Union[pyrogram.types.Chat, None] = await get_chat_with_notify(
                user_client=self.client,
                bot_client=client,
                bot_message=message,
                chat_id=target_chat_id,
                error_msg=_('⬇️Target channel does not exist\n{target_link}').format(target_link=target_link)
            )
            if not all([origin_chat, target_chat]):
                return None
            my_id = await get_my_id(client)
            if target_chat.id == my_id:
                await client.send_message(
                    chat_id=message.from_user.id,
                    text=_('⚠️Cannot forward to this bot'),
                    reply_parameters=ReplyParameters(message_id=message.id)
                )
                return None
            storage_id: list = []
            last_message = await client.send_message(
                chat_id=message.from_user.id,
                reply_parameters=ReplyParameters(message_id=message.id),
                link_preview_options=BotBase.LINK_PREVIEW_OPTIONS,
                text=loading
            )
            # 媒体组在源频道中连续返回,按 media_group_id(raw层grouped_id)本地分组,即可零RPC拿到整组消息ID,待组结束再整体转发并合并为一条日志。
            pending_group_id = None
            pending_messages: list = []
            async for i in self.client.get_chat_history(
                    chat_id=origin_chat.id,
                    offset_id=start_id,
                    max_id=end_id,
                    reverse=True
            ):
                try:
                    message_id = i.id
                    media_group_id = getattr(i, 'media_group_id', None)
                    if media_group_id is not None:
                        # 同组消息连续到达,先收集整组ID,组结束后再整体转发。
                        if pending_group_id is None:
                            pending_group_id = media_group_id
                            pending_messages = [i]
                        elif media_group_id == pending_group_id:
                            pending_messages.append(i)
                        else:
                            # 理论上媒体组连续不会出现新组,保险起见先结算旧组。
                            group_messages = pending_messages
                            pending_group_id = media_group_id
                            pending_messages = [i]
                            await self.forward_media_group(
                                client=client,
                                group_messages=group_messages,
                                origin_chat_id=origin_chat_id,
                                target_chat_id=target_chat_id,
                                target_link=target_link,
                                storage_id=storage_id,
                                owner=owner
                            )
                        continue
                    # 非媒体组消息,若前面有未结算的媒体组,先结算该媒体组。
                    if pending_group_id is not None:
                        group_messages = pending_messages
                        pending_group_id = None
                        pending_messages = []
                        await self.forward_media_group(
                            client=client,
                            group_messages=group_messages,
                            origin_chat_id=origin_chat_id,
                            target_chat_id=target_chat_id,
                            target_link=target_link,
                            storage_id=storage_id,
                            owner=owner
                        )
                    await self.forward(
                        client=client,
                        message=i,
                        message_id=message_id,
                        origin_chat_id=origin_chat_id,
                        target_chat_id=target_chat_id,
                        target_link=target_link,
                        owner=owner
                    )
                    storage_id.append(message_id)
                except (ChatForwardsRestricted_400, ChatForwardsRestricted_406):
                    channel = '@' + origin_chat.username if isinstance(
                        getattr(origin_chat, 'username'),
                        str) else ''
                    if not self.gc.download_upload:
                        bot_message = await client.send_rich_message(
                            chat_id=message.from_user.id,
                            reply_parameters=ReplyParameters(message_id=message.id),
                            rich_message=pyrogram.types.InputRichMessage(
                                blocks=[
                                    pyrogram.types.InputRichBlockParagraph(
                                        text=rich_text(_(
                                            '⚠️Cannot forward\n`{origin_link}`\n{channel} has content protection restrictions.').format(
                                            origin_link=origin_link,
                                            channel=channel
                                        )
                                        )
                                    ),
                                    *KeyboardMethods.restrict_forward_button()
                                ],
                                skip_entity_detection=True
                            )
                        )
                        self.cd.set(bot_message.id, {
                            'origin_link': origin_link,
                            'target_link': target_link,
                            'start_id': start_id,
                            'end_id': end_id
                        })
                        return None
                    original_text = self.last_message.text
                    try:
                        self.last_message.text = f'/download {origin_link} {start_id} {end_id}'
                        await self.get_download_link_from_bot(
                            client=self.last_client,
                            message=self.last_message,
                            with_upload={
                                'link': target_link,
                                'file_name': None,
                                'with_delete': self.gc.upload_delete,
                                'send_as_media_group': True,
                                'owner': owner
                            },
                            owner=owner
                        )
                    finally:
                        self.last_message.text = original_text
                    # 内容保护:回退至下载后上传,把 loading 提示就地改为回退通知,避免静默删除且无反馈。
                    last_message = await self.safe_edit_message(
                        client=client, message=message,
                        last_message_id=last_message.id,
                        text=(
                            _('⚠️`{origin_link}`\n{channel} has content protection restrictions; forwarding has fallen back to download-then-upload\n(Messages sent via `/forward` with download-then-upload cannot be filtered by `[Forward settings]`)').format(
                                origin_link=origin_link,
                                channel=channel
                            )
                        ),
                    )
                    break
                except Exception as e:
                    log.warning(
                        _('[Channel]:"{origin_chat_id}",[Message ID]:"{message_id}" ➡️ [Channel]:"{target_chat_id}",[Status]:Forward failure,[Reason]:"{error}"').format(
                            origin_chat_id=origin_chat_id,
                            message_id=i.id,
                            target_chat_id=target_chat_id,
                            error=e
                        ))
                    await asyncio.create_task(
                        self.done_notice(
                            _('"{origin_chat_id}",[Message ID]:{message_id} ➡️ "{target_chat_id}",Forward failure。\n(see the terminal for details)').format(
                                origin_chat_id=origin_chat_id,
                                message_id=i.id,
                                target_chat_id=target_chat_id
                            ),
                            requester=owner,
                            notice_type=NoticeType.FORWARD
                        )
                    )
            else:
                if pending_group_id is not None:
                    # 循环正常结束时,结算末尾尚未转发的媒体组。
                    group_messages = pending_messages
                    try:
                        await self.forward_media_group(
                            client=client,
                            group_messages=group_messages,
                            origin_chat_id=origin_chat_id,
                            target_chat_id=target_chat_id,
                            target_link=target_link,
                            storage_id=storage_id,
                            owner=owner
                        )
                    except (ChatForwardsRestricted_400, ChatForwardsRestricted_406):
                        # 末尾媒体组转发受限,与循环内保持一致转为整段下载后上传。
                        channel = '@' + origin_chat.username if isinstance(
                            getattr(origin_chat, 'username'), str) else ''
                        if not self.gc.download_upload:
                            bot_message = await client.send_rich_message(
                                chat_id=message.from_user.id,
                                reply_parameters=ReplyParameters(message_id=message.id),
                                rich_message=pyrogram.types.InputRichMessage(
                                    blocks=[
                                        pyrogram.types.InputRichBlockParagraph(
                                            text=rich_text(_(
                                                '⚠️Cannot forward\n`{origin_link}`\n{channel} has content protection restrictions.').format(
                                                origin_link=origin_link,
                                                channel=channel
                                            )
                                            )
                                        ),
                                        *KeyboardMethods.restrict_forward_button()
                                    ],
                                    skip_entity_detection=True
                                )
                            )
                            self.cd.set(bot_message.id, {
                                'origin_link': origin_link,
                                'target_link': target_link,
                                'start_id': start_id,
                                'end_id': end_id
                            })
                            return None
                        self.last_message.text = f'/download {origin_link} {start_id} {end_id}'
                        await self.get_download_link_from_bot(
                            client=self.last_client,
                            message=self.last_message,
                            with_upload={
                                'link': target_link,
                                'file_name': None,
                                'with_delete': self.gc.upload_delete,
                                'send_as_media_group': True
                            }
                        )
                        # 内容保护:回退至下载后上传,把 loading 提示就地改为回退通知,避免静默删除且无反馈。
                        last_message = await self.safe_edit_message(
                            client=client, message=message,
                            last_message_id=last_message.id,
                            text=(
                                _('`{link}`\n⚠️{channel} has content protection restriction, the forward task has fallen back to download-then-upload\n(Messages sent via the `/forward` command as download-then-upload cannot be filtered by `[forward settings]`)').format(
                                    link=origin_link,
                                    channel=channel
                                )
                            ),
                        )
                        return None
                if not storage_id:
                    last_message = await self.safe_edit_message(
                        client=client,
                        message=message,
                        last_message_id=last_message.id,
                        text=safe_message(_('🌫️No valid messages found'))
                    )
                    return None
                invalid_id: list = []
                for i in range(start_id, end_id + 1):
                    if i not in storage_id:
                        invalid_id.append(i)
                if invalid_id:
                    if len(invalid_id) > BotBase.MAX_BOT_NOTICE_ITEMS:
                        # 缺失过多时逐条列出会反复编辑甚至重发消息,极易触发风控,改为只提示跳过条数。
                        last_message = await self.safe_edit_message(
                            client=client,
                            message=message,
                            last_message_id=last_message.id,
                            text=safe_message(BotMessage.TOO_MANY_INVALID_FORWARD_MESSAGE.format(count=len(invalid_id)))
                        )
                    else:
                        last_message = await self.safe_edit_message(
                            client=client,
                            message=message,
                            last_message_id=last_message.id,
                            text=safe_message(BotMessage.INVALID)
                        )
                        invalid_chat = await format_chat_link(
                            link=origin_link,
                            client=self.client,
                            topic=origin_chat.is_forum
                        )
                        invalid_chat = invalid_chat if invalid_chat else 'Your Saved Messages'
                        invalid_text = '\n'.join(f'{invalid_chat}/{i}' for i in invalid_id)
                        await safe_delete_message(last_message) if len(invalid_text) >= 3969 else None
                        last_message = await self.safe_edit_message(
                            client=client,
                            message=message,
                            last_message_id=last_message.id,
                            text=safe_message(f'{last_message.text}\n{invalid_text}'),
                            entities=last_message.entities
                        )
                direct_url: str = await format_chat_link(
                    link=target_link,
                    client=self.client,
                    topic=target_chat.is_forum
                )
                last_message = await self.safe_edit_message(
                    client=client,
                    message=message,
                    last_message_id=last_message.id,
                    text=safe_message(
                        _('{text}\n🌟 Forward task completed\n(If a forwarding filter rule is set, see the terminal for forwarding records, not shown here)').format(
                            text=last_message.text.strip(loading)
                        )),
                    button_blocks=[
                        pyrogram.types.InputRichBlockButtons(buttons=[
                            pyrogram.types.RichMessageButton(
                                BotButton.CLICK_VIEW,
                                url=direct_url
                            )
                        ])
                    ] if direct_url else None
                )
        except AttributeError as e:
            log.exception(_('Error while forwarding due to "{error}"').format(error=e))
            await client.send_message(
                chat_id=message.from_user.id,
                reply_parameters=ReplyParameters(message_id=message.id),
                text=_('⬇️Error.\n(See the terminal for details)')
            )
        except (ValueError, KeyError, UsernameInvalid, ChatWriteForbidden):
            msg: str = ''
            if any('/c' in link for link in (origin_link, target_link)):
                msg = _(
                    '(For private or topic channels, the current account must join the source channel, and the target channel must allow uploads)')
            await client.send_message(
                chat_id=message.from_user.id,
                reply_parameters=ReplyParameters(message_id=message.id),
                text=_('❌No valid link found.\n') + msg
            )
        except Exception as e:
            log.exception(_('Error while forwarding due to "{error}"').format(error=e))
            await client.send_message(
                chat_id=message.from_user.id,
                reply_parameters=ReplyParameters(message_id=message.id),
                text=_('⬇️Error.\n(See the terminal for details)')
            )
        finally:
            if last_message and getattr(last_message, 'text', '') == loading:
                await safe_delete_message(last_message)
