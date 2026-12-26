# coding=UTF-8
# Author:Gentlesprite
# Software:PyCharm
# File:parse_download_command.py
from typing import (
    Dict,
    Union
)

import pyrogram

from trmd.utils import safe_index
from trmd.enums import BotMessage


class ParseDownloadCommand:
    async def parse_download_command(
            self,
            text: str,
            client: pyrogram.Client,
            message: pyrogram.types.Message,
            requester: Union[int, None] = None,
            with_upload: Union[dict, None] = None
    ) -> Union[Dict[str, Union[set, pyrogram.types.Message, None]], None]:
        """解析/download命令(含裸链规整后的),返回链接信息。"""
        link: list = text.split()
        link.remove('/download') if '/download' in link else None
        link = [j.rstrip('/') for j in link]
        if (
                safe_index(link, 0, '').startswith('https://t.me/') and
                not safe_index(link, 1, 'https://t.me/').startswith('https://t.me/') and
                len(link) == 3
        ):
            # v1.5.1 支持范围下载。
            start_id: int = int(safe_index(link, 1, -1))
            end_id: int = int(safe_index(link, 2, -1))
            if not await self.check_download_range(
                    start_id=start_id,
                    end_id=end_id,
                    client=client,
                    message=message
            ):
                return None
            right_link: set = set()
            invalid_link: set = set()
            for i in range(start_id, end_id + 1):
                right_link.add(f'{link[0]}/{i}?single')  # v1.6.7 修复范围下载链接为组时,重复下载问题。
        else:
            right_link: set = set([j for j in link if j.startswith('https://t.me/')])
            invalid_link: set = set([j for j in link if not j.startswith('https://t.me/')])
        if right_link:
            if with_upload:
                # 下载后上传场景下,下载环节的通知由后续上传结果统一反馈,这里不再单独发送,避免重复刷屏。
                # 直接静默返回,绝不走到下方的 TOO_MANY_MESSAGE 等通知分支。
                return {
                    'right_link': right_link,
                    'invalid_link': invalid_link,
                    'last_bot_message': None
                }
            # 非下载后上传路径:正常发送下载创建通知(链接过多时改为提示通知已禁用)。
            link_count: int = len(right_link) + len(invalid_link)
            if link_count <= self.MAX_BOT_NOTICE_ITEMS:
                notify_text: list = self.update_text(
                    right_link=right_link,
                    invalid_link=invalid_link
                )
            elif invalid_link:
                notify_text: list = [BotMessage.TOO_MANY_INVALID_DOWNLOAD_MESSAGE.format(count=len(invalid_link))]
            else:
                notify_text: list = ['\n'.join([BotMessage.TASK_ASSIGN, BotMessage.TOO_MANY_MESSAGE])]
            return {
                'right_link': right_link,
                'invalid_link': invalid_link,
                'last_bot_message': await self.safe_process_message(
                    client=client, message=message, requester=requester,
                    text=notify_text
                )
            }
        else:
            return None
