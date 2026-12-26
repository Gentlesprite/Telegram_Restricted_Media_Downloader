# coding=UTF-8
# Author:Gentlesprite
# Software:PyCharm
# File:forward.py
import asyncio

from typing import (
    Union,
    Optional
)

import pyrogram
from pyrogram.types.messages_and_media import ReplyParameters
from pyrogram.errors.exceptions.forbidden_403 import ChatWriteForbidden
from pyrogram.errors import (
    FloodWait,
    FloodPremiumWait
)
from pyrogram.errors.exceptions.bad_request_400 import (
    ChatForwardsRestricted as ChatForwardsRestricted_400
)
from pyrogram.errors.exceptions.not_acceptable_406 import (
    ChatForwardsRestricted as ChatForwardsRestricted_406
)

from trmd import (
    log,
    console
)
from trmd.language import _
from trmd.stdio import ConnectionStatus
from trmd.utils import (
    LimitCall,
    rich_text
)
from trmd.enums import (
    BotButton,
    NoticeType,
    BotCallbackText
)


class Forward:
    async def forward(
            self,
            client: pyrogram.Client,
            message: pyrogram.types.Message,
            message_id: int,
            origin_chat_id: Union[str, int],
            target_chat_id: Union[str, int],
            target_link: str,
            download_upload: Optional[bool] = False,
            media_group: Optional[list] = None,
            owner: Union[int, None] = None
    ):
        try:
            if not self.check_type(message):
                console.log(
                    _('[Channel]:"{origin_chat_id}",[Message ID]:"{message_id}" ➡️ [Channel]:"{target_chat_id}",[Status]:Skip forward.').format(
                        origin_chat_id=origin_chat_id,
                        message_id=message_id,
                        target_chat_id=target_chat_id
                    )
                )
                await asyncio.create_task(
                    self.done_notice(
                        _('"{origin_chat_id}",[Message ID]:{message_id} ➡️ "{target_chat_id}",Skip forward(this type is filtered).').format(
                            origin_chat_id=origin_chat_id,
                            message_id=message_id,
                            target_chat_id=target_chat_id
                        ),
                        requester=owner,
                        notice_type=NoticeType.FORWARD
                    )
                )
                return None
            # 全局暂停时不进行转发,等待恢复后再继续。
            while self.is_paused:
                await self.pause_event.wait()
            # 限制每分钟的转发次数,避免转发过快触发风控。
            await self.forward_limit_call.wait() if isinstance(self.forward_limit_call, LimitCall) else None
            if media_group:
                while True:
                    try:
                        await self.client.copy_media_group(
                            chat_id=target_chat_id,
                            from_chat_id=origin_chat_id,
                            message_id=message_id,
                            disable_notification=True
                        )
                        break
                    except (FloodWait, FloodPremiumWait) as e:
                        amount = e.value
                        ConnectionStatus.enter_flood(
                            _('[{client_name}] Too many requests to forward messages, wait {seconds} seconds before continuing.').format(
                                client_name=self.client.name,
                                seconds=amount
                            )
                        )
                        await asyncio.sleep(amount)
                        ConnectionStatus.leave_flood()
            elif getattr(message, 'text', False):
                while True:
                    try:
                        await self.client.send_message(
                            chat_id=target_chat_id,
                            text=message.text,
                            entities=getattr(message, 'entities', None),
                            disable_notification=True,
                            protect_content=False
                        )
                        break
                    except (FloodWait, FloodPremiumWait) as e:
                        amount = e.value
                        ConnectionStatus.enter_flood(
                            _('[{client_name}] Too many requests to send messages, wait {seconds} seconds before continuing.').format(
                                client_name=self.client.name,
                                seconds=amount
                            )
                        )
                        await asyncio.sleep(amount)
                        ConnectionStatus.leave_flood()
                    except Exception as e:
                        log.error(_('Unable to forward the message "{text}" due to "{error}"').format(
                            text=message.text,
                            error=e
                        ))
                        break
            else:
                while True:
                    try:
                        await self.client.copy_message(
                            chat_id=target_chat_id,
                            from_chat_id=origin_chat_id,
                            message_id=message_id,
                            disable_notification=True,
                            protect_content=False
                        )
                        break
                    except (FloodWait, FloodPremiumWait) as e:
                        amount = e.value
                        ConnectionStatus.enter_flood(
                            _('[{client_name}] Too many requests to forward messages, wait {seconds} seconds before continuing.').format(
                                client_name=self.client.name,
                                seconds=amount
                            )
                        )
                        await asyncio.sleep(amount)
                        ConnectionStatus.leave_flood()
            p_message_id = ','.join(map(str, media_group)) if media_group else message_id
            console.log(
                _('[Channel]:"{origin_chat_id}",[Message ID]:"{message_id}" ➡️ [Channel]:"{target_chat_id}",[Status]:Forward success.').format(
                    origin_chat_id=origin_chat_id,
                    message_id=p_message_id,
                    target_chat_id=target_chat_id
                )
            )
            await asyncio.create_task(
                self.done_notice(
                    _('"{origin_chat_id}",[Message ID]:{message_id} ➡️ "{target_chat_id}",Forward success.').format(
                        origin_chat_id=origin_chat_id,
                        message_id=p_message_id,
                        target_chat_id=target_chat_id
                    ),
                    requester=owner,
                    notice_type=NoticeType.FORWARD
                )
            )
        except (ChatForwardsRestricted_400, ChatForwardsRestricted_406):
            if not download_upload:
                if (
                        getattr(getattr(message, 'chat', None), 'is_creator', False) or
                        getattr(getattr(message, 'chat', None), 'is_admin', False)
                ) and (
                        getattr(getattr(message, 'from_user', None), 'id', -1) ==
                        getattr(getattr(client, 'me', None), 'id', None)
                ):
                    return None
                raise
            link = message.link
            if not self.gc.download_upload:
                await self.bot.send_rich_message(
                    # 谁创建的转发任务就通知谁;未记录创建者时回退到登录账号自己。
                    chat_id=owner if owner is not None else client.me.id,
                    reply_parameters=ReplyParameters(message_id=message_id),
                    rich_message=pyrogram.types.InputRichMessage(
                        blocks=[
                            pyrogram.types.InputRichBlockParagraph(
                                text=rich_text(
                                    _(
                                        '⚠️Unable to forward\n`{link}`\nContent protection restriction (you can set download-then-upload on restricted forwarding in [Settings] -> [Upload Settings]).').format(
                                        link=link
                                    )
                                )
                            ),
                            pyrogram.types.InputRichBlockButtons(buttons=[
                                pyrogram.types.RichMessageButton(
                                    BotButton.SETTING,
                                    callback_data=BotCallbackText.SETTING,
                                    style=pyrogram.enums.ButtonStyle.PRIMARY
                                )
                            ])
                        ],
                        skip_entity_detection=True
                    )
                )
                return None
            original_text = self.last_message.text
            try:
                self.last_message.text = f'/download {link}?single'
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
            p = _('「📥📤Download and upload task」[Channel]:"{chat_id}",[Link]:"{link}".').format(
                chat_id=target_chat_id, link=link)
            console.log(p, style='#FF4689')
            log.info(p)
