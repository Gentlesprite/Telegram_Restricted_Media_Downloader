# coding=UTF-8
# Author:Gentlesprite
# Software:PyCharm
# File:forward_media_group.py
from typing import Union

import pyrogram


class ForwardMediaGroup:
    async def forward_media_group(
            self,
            client: pyrogram.Client,
            group_messages: list,
            origin_chat_id: Union[str, int],
            target_chat_id: Union[str, int],
            target_link: str,
            storage_id: list,
            owner: Union[int, None] = None
    ):
        """结算媒体组,组内混合了被过滤的类型时退化为逐条转发,避免整体转发绕过过滤设置。"""
        group_ids = sorted(m.id for m in group_messages)
        passed = [m for m in group_messages if self.check_type(m)]
        if passed and len(passed) != len(group_messages):
            # 组内混合了被过滤的类型,退化为逐条转发,由forward内的check_type决定转发或跳过。
            for m in group_messages:
                await self.forward(
                    client=client,
                    message=m,
                    message_id=m.id,
                    origin_chat_id=origin_chat_id,
                    target_chat_id=target_chat_id,
                    target_link=target_link,
                    owner=owner
                )
                storage_id.append(m.id)
            return None
        await self.forward(
            client=client,
            message=group_messages[0],
            message_id=group_ids[0],
            origin_chat_id=origin_chat_id,
            target_chat_id=target_chat_id,
            target_link=target_link,
            media_group=group_ids,
            owner=owner
        )
        storage_id.extend(group_ids)
