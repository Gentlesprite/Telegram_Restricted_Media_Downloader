# coding=UTF-8
# Author:Gentlesprite
# Software:PyCharm
# File:listen_forward.py
from typing import Union

import pyrogram
from pyrogram.errors.exceptions.bad_request_400 import UsernameInvalid
from pyrogram.errors.exceptions.forbidden_403 import ChatWriteForbidden

from trmd import log
from trmd.language import _
from trmd.utils import (
    parse_link,
    extract_topic_id_from_message,
    extract_topic_id_from_link
)


class ListenForward:
    async def listen_forward(
            self,
            client: pyrogram.Client,
            message: pyrogram.types.Message
    ):
        try:
            link: str = message.link
            meta = await parse_link(client=self.client, link=link)
            listen_chat_id = meta.get('chat_id')
            listen_topic_id = extract_topic_id_from_message(message)
            for m in self.listen_forward_chat:
                listen_link, target_link = m.split()
                _listen_link_meta = await parse_link(
                    client=self.client,
                    link=listen_link
                )
                _target_link_meta = await parse_link(
                    client=self.client,
                    link=target_link
                )
                _listen_chat_id = _listen_link_meta.get('chat_id')
                _listen_topic_id = extract_topic_id_from_link(
                    listen_link, getattr(getattr(message, 'chat', None), 'is_forum', False))
                _target_chat_id = _target_link_meta.get('chat_id')
                # me和self规则的来源用message.chat.id匹配收藏,其余规则沿用message.link的解析结果。
                if _listen_chat_id in ('me', 'self'):
                    is_source_match = message.chat.id == getattr(getattr(client, 'me', None), 'id', None)
                else:
                    is_source_match = listen_chat_id == _listen_chat_id
                    # 规则指定topic时,再校验消息的topic是否一致,避免同频道多话题规则互相误命中。
                    if _listen_topic_id is not None:
                        is_source_match = is_source_match and listen_topic_id == _listen_topic_id
                if is_source_match:
                    try:
                        media_group_ids = await message.get_media_group()
                        if not media_group_ids:
                            raise ValueError
                        if (
                                not self.gc.forward_type.get('video') or
                                not self.gc.forward_type.get('photo')
                        ):
                            log.warning(
                                _('Because photo or video forwarding is filtered, it will no longer be sent as a media group.'))
                            raise ValueError
                        if (
                                getattr(getattr(message, 'chat', None), 'is_creator', False) or
                                getattr(getattr(message, 'chat', None), 'is_admin', False)
                        ) and (
                                getattr(getattr(message, 'from_user', None), 'id', -1) ==
                                getattr(getattr(client, 'me', None), 'id', None)
                        ):
                            pass
                        elif (
                                getattr(getattr(message, 'chat', None), 'has_protected_content', False) or
                                getattr(getattr(message, 'sender_chat', None), 'has_protected_content', False) or
                                getattr(message, 'has_protected_content', False)
                        ):
                            raise ValueError
                        if not self.handle_media_groups.get(listen_chat_id):
                            self.handle_media_groups[listen_chat_id] = set()
                        if listen_chat_id in self.handle_media_groups and message.id not in self.handle_media_groups.get(
                                listen_chat_id):
                            ids: set = set()
                            for peer_message in media_group_ids:
                                peer_id = peer_message.id
                                ids.add(peer_id)
                            if ids:
                                old_ids: Union[None, set] = self.handle_media_groups.get(listen_chat_id)
                                if old_ids and isinstance(old_ids, set):
                                    old_ids.update(ids)
                                    self.handle_media_groups[listen_chat_id] = old_ids
                                else:
                                    self.handle_media_groups[listen_chat_id] = ids
                            await self.forward(
                                client=client,
                                message=message,
                                message_id=message.id,
                                origin_chat_id=_listen_chat_id,
                                target_chat_id=_target_chat_id,
                                target_link=target_link,
                                download_upload=False,
                                media_group=sorted(ids),
                                owner=self.listen_forward_owner.get(m)
                            )
                            break
                        break
                    except ValueError:
                        pass
                    await self.forward(
                        client=client,
                        message=message,
                        message_id=message.id,
                        origin_chat_id=_listen_chat_id,
                        target_chat_id=_target_chat_id,
                        target_link=target_link,
                        download_upload=True,
                        owner=self.listen_forward_owner.get(m)
                    )
        except (ValueError, KeyError, UsernameInvalid, ChatWriteForbidden) as e:
            log.error(
                _('Error in listen forward due to "{error}" The channel nature may have changed, including but not limited to (channel dissolved, channel name changed, channel type changed, the account has no upload permission in the target channel, the account was removed from the current channel).').format(
                    error=e))
        except Exception as e:
            log.exception(_('Error in listen forward due to "{error}"').format(error=e))
