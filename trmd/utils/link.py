# coding=UTF-8
# Author:Gentlesprite
# Software:PyCharm
# File:link.py
import re

from typing import (
    Tuple,
    Union,
    Optional
)
from urllib.parse import (
    parse_qs,
    urlparse
)

import pyrogram

from pyrogram import utils
from pyrogram.types.messages_and_media import ReplyParameters
from pyrogram.errors.exceptions.bad_request_400 import MsgIdInvalid

from trmd import log
from trmd.language import _
from trmd.enums import (
    Link,
    LinkType,
    DownloadType
)


async def parse_link(client: pyrogram.Client, link: str) -> dict:
    # https://github.com/tangyoha/telegram_media_downloader/blob/master/module/pyrogram_extension.py#L1092
    try:
        link = extract_info_from_link(link)
        if link.comment_id:
            chat = await client.get_chat(link.group_id)
            if chat:
                return {
                    'chat_id': chat.linked_chat.id,
                    'comment_id': link.comment_id,
                    'topic_id': link.topic_id
                }

        return {
            'chat_id': link.group_id,
            'comment_id': link.post_id,
            'topic_id': link.topic_id
        }
    except Exception:
        raise ValueError(_('Invalid message link'))


def parse_chat_id(
        link: str,
        fallback: Union[str, int, None] = None
) -> str:
    """从链接解析频道显示口径的chat_id。

    与下载板块的get_message_by_link同源:该函数用正则取group(1)原样作chat_id(用户名链接保留
    用户名),仅/c/私密链接经utils.get_channel_id转为-100数字ID;评论?comment=在解析前已被剥离,
    故评论链接同样按原频道用户名解析。此处用extract_chat_id_from_link复刻该口径:
    - 用户名链接(含评论与话题链接)返回用户名;
    - 私密/c/链接解析出数字ID时回退fallback(记录入库的message.chat.id,同为-100数字ID);
    - 链接非t.me域名或解析失败同样回退fallback。
    fallback本身已是展示口径(非空且非-100数字ID,如用户名)时直接采用,不再解析,避免覆盖。
    """
    if fallback is not None and not str(fallback).startswith('-100'):
        return str(fallback)
    # 域名口径与下载板块的链接正则一致(接受无协议与www/telegram.me等变体),大小写不敏感;
    # 杂串由域名校验挡下:extract_chat_id_from_link本身不校验域名。
    url: str = str(link) if link else ''
    if url and not re.match(r'^https?://', url, re.I):
        url = f'https://{url}'
    if not url or not re.match(r'^https?://(?:www\.)?t(?:elegram)?\.(?:org|me|dog)/', url, re.I):
        return str(fallback) if fallback is not None else ''
    chat_id = extract_chat_id_from_link(url)
    if chat_id is not None and not str(chat_id).startswith('-100'):
        return str(chat_id)
    return str(fallback) if fallback is not None else ''


def extract_info_from_link(link: str) -> Link:
    # https://github.com/tangyoha/telegram_media_downloader/blob/master/utils/format.py#L220
    if link in ('me', 'self'):
        return Link(group_id=link)

    try:
        u = urlparse(link)
        paths = [p for p in u.path.split('/') if p]
        query = parse_qs(u.query)
    except ValueError:
        return Link()

    result = Link()

    if 'comment' in query:
        result.group_id = paths[0]
        result.comment_id = int(query['comment'][0])
    elif len(paths) == 1 and paths[0] != 'c':
        result.group_id = paths[0]
    elif len(paths) == 2:
        if paths[0] == 'c':
            result.group_id = int(f'-100{paths[1]}')
        else:
            result.group_id = paths[0]
            result.post_id = int(paths[1])
    elif len(paths) == 3:
        if paths[0] == 'c':
            result.group_id = int(f'-100{paths[1]}')
            result.post_id = int(paths[2])
        else:
            result.group_id = paths[0]
            result.topic_id = int(paths[1])
            result.post_id = int(paths[2])
    elif len(paths) == 4 and paths[0] == 'c':
        result.group_id = int(f'-100{paths[1]}')
        result.topic_id = int(paths[2])
        result.post_id = int(paths[3])

    return result


def extract_topic_id_from_link(link: str, is_forum: bool) -> Union[int, None]:
    """从链接解析话题id,统一不同链接格式,非话题频道返回None。

    带消息id的链接必定是话题,取topic_id;仅一段数字的链接按频道是否为论坛决定是话题还是消息。
    """
    info = extract_info_from_link(link)
    if info.topic_id is not None:
        return info.topic_id
    if info.post_id is not None and is_forum:
        return info.post_id
    return None


def extract_topic_id_from_message(message) -> Union[int, None]:
    """从消息解析话题id,兼容默认话题1无话题段的情况。

    默认话题的消息message_thread_id为None,链接不含话题段,此时归为话题1。
    """
    info = extract_info_from_link(message.link)
    if info.topic_id is not None:
        return info.topic_id
    # forum频道且链接只有单段数字时,是默认话题1,不是普通消息id。
    if getattr(getattr(message, 'chat', None), 'is_forum', False):
        return 1
    return None


def extract_chat_id_from_link(link: str) -> Union[str, int, None]:
    """从消息链接提取chat_id,借鉴extract_info_from_link的本地解析,仅取parse_chat_id所需内容。

    与extract_info_from_link的区别:不解析comment、topic_id、post_id,也不读取query——
    评论?comment=是parse_link触发get_chat的RPC条件,此处无需评论信息,从根上不碰。
    域名合法性由调用方校验;用户名保留链接中的原始大小写,不做lower改写。
    """
    try:
        u = urlparse(link)
        paths = [p for p in u.path.split('/') if p]
    except ValueError:
        return None
    if not paths:
        return None
    if paths[0] == 'c':
        if len(paths) >= 2 and paths[1].isascii() and paths[1].isdigit():
            return int(f'-100{int(paths[1])}')
        return None
    # 用户名链接(含话题三段):第一段即用户名。
    return paths[0]


async def get_message_by_link(
        client: pyrogram.Client,
        link: str,
        single_link: bool = False  # 为True时,将每个链接都视作是单文件。
) -> Union[dict, None]:
    origin_link: str = link
    record_type: set = set()
    link: str = link[:-1] if link.endswith('/') else link
    if '?single&comment' in link:  # v1.1.0修复讨论组中附带?single时不下载的问题。
        record_type.add(LinkType.COMMENT)
        single_link = True
    if '?single' in link:
        link: str = link.split('?single')[0]
        single_link = True
    if '?comment' in link:  # 链接中包含?comment表示用户需要同时下载评论中的媒体。
        link = link.split('?comment')[0]
        record_type.add(LinkType.COMMENT)
    if link.count('/') >= 5 or 't.me/c/' in link:
        if link.startswith('https://t.me/c/'):
            count: int = link.split('https://t.me/c/')[1].count('/')
            record_type.add(LinkType.TOPIC) if count == 2 else None
        elif link.startswith('https://t.me'):
            record_type.add(LinkType.TOPIC)

    # https://github.com/kurigram-org/kurigram/blob/main/pyrogram/methods/messages/get_messages.py#L207
    match = re.match(
        r'^(?:https?://)?(?:www\.)?(?:t(?:elegram)?\.(?:org|me|dog)/(?:c/)?)([\w]+)(?:/\d+)*/(\d+)/?$',  # noqa.
        link.lower())
    if not match:
        raise ValueError(_('Invalid message link'))

    try:
        chat_id = utils.get_channel_id(int(match.group(1)))
    except ValueError:
        chat_id = match.group(1)
    message_id: int = int(match.group(2))
    log.info(_('Parsing link: "{link}", channel: "{chat_id}", message ID: "{message_id}".').format(
        link=link,
        chat_id=chat_id,
        message_id=message_id
    ))
    comment_message: list = []
    if LinkType.COMMENT in record_type:
        # 如果用户需要同时下载媒体下面的评论,把评论中的所有信息放入列表一起返回。
        async for comment in client.get_discussion_replies(chat_id, message_id):
            if not any(getattr(comment, dtype) for dtype in DownloadType()):
                continue
            if single_link:  # 处理单链接情况。
                if '=' in origin_link and int(origin_link.split('=')[-1]) != comment.id:
                    continue
            comment_message.append(comment)
        log.info(_('Found "{count}" media in comments of link: "{link}".').format(
            link=link,
            count=len(comment_message)
        ))
    message = await client.get_messages(chat_id=chat_id, message_ids=message_id)
    is_group, group_message = await __is_group(message)
    if single_link:
        is_group = False
        group_message: Union[list, None] = None
    if is_group or comment_message:  # 组或评论区。
        try:  # v1.1.2解决当group返回None时出现comment无法下载的问题。
            group_message.extend(comment_message) if comment_message else None
        except AttributeError:
            if comment_message and group_message is None:
                group_message: list = []
                group_message.extend(comment_message)
        if comment_message:
            link_type: str = LinkType.TOPIC if LinkType.TOPIC in record_type else LinkType.COMMENT
            log.info(_('Link: "{link}" resolved to "{link_type}", media count: "{count}".').format(
                link=link,
                link_type=link_type,
                count=len(group_message)
            ))
            return {
                'link_type': link_type,
                'chat_id': chat_id,
                'message': group_message,
                'member_num': len(group_message)
            }
        else:
            link_type = LinkType.TOPIC if LinkType.TOPIC in record_type else LinkType.GROUP
            log.info(_('Link: "{link}" resolved to "{link_type}", media count: "{count}".').format(
                link=link,
                link_type=link_type,
                count=len(group_message)
            ))
            return {
                'link_type': link_type,
                'chat_id': chat_id,
                'message': group_message,
                'member_num': len(group_message)
            }
    elif is_group is False and group_message is None:  # 单文件。
        link_type = LinkType.TOPIC if LinkType.TOPIC in record_type else LinkType.SINGLE
        log.info(_('Link: "{link}" resolved to "{link_type}", media count: "{count}".').format(
            link=link,
            link_type=link_type,
            count=1
        ))
        return {
            'link_type': link_type,
            'chat_id': chat_id,
            'message': message,
            'member_num': 1
        }
    elif is_group is None and group_message is None:
        raise MsgIdInvalid(_(
            'The message does not exist, the channel has been disbanded or is not in the channel'))
    elif is_group is None and group_message == 0:
        raise Exception(_('Link parsing error'))
    else:
        raise Exception(_('Unknown error'))


async def __is_group(message) -> Tuple[Union[bool, None], Union[list, None]]:
    try:
        return True, await message.get_media_group()
    except ValueError:
        return False, None  # v1.0.4 修改单文件无法下载问题。
    except AttributeError:
        return None, None


async def get_chat_with_notify(
        user_client: pyrogram.Client,
        chat_id: Union[int, str],
        error_msg: Optional[str] = None,
        bot_client: Optional[pyrogram.Client] = None,
        bot_message: Optional[pyrogram.types.Message] = None
) -> Union[pyrogram.types.Chat, None]:
    try:
        chat = await user_client.get_chat(chat_id)
        return chat
    except Exception:  # noqa.
        if all([bot_client, bot_message]):
            await bot_client.send_message(
                chat_id=bot_message.from_user.id,
                reply_parameters=ReplyParameters(message_id=bot_message.id),
                text=error_msg if error_msg else ''
            )
        return None


async def get_valid_chat_id(
        link: Union[int, str],
        user_client: pyrogram.Client,
        bot_client: Union[pyrogram.Client] = None,
        bot_message: Union[pyrogram.types.Message] = None,
        error_msg: Union[str] = None
) -> Union[int, str, None]:
    m = await parse_link(
        client=user_client,
        link=link
    )
    if not await get_chat_with_notify(
            user_client=user_client,
            chat_id=m.get('chat_id'),
            bot_client=bot_client,
            bot_message=bot_message,
            error_msg=error_msg if error_msg else ''
    ):
        return None
    return m.get('chat_id')


async def format_chat_link(
        link: str,
        client: pyrogram.Client,
        topic: bool = False
) -> str:
    if link in ('me', 'self'):
        chat = await client.get_chat(link)
        return 'https://t.me/' + chat.username if chat.username else None
    parts: list = link.strip('/').split('/')
    len_parts: int = len(parts)
    result: Union[str, None] = None
    if len_parts > 3 and topic is False:
        # 判断是否是/c/类型的频道链接(确保是独立的'c'部分)。
        if parts[3] == 'c' and len_parts >= 5:  # 对于/c/类型。
            if len_parts >= 6:
                # 6个部分时,保留前5个部分 (去掉最后一个)。
                result = '/'.join(parts[:5])  # https://t.me/c/2530641322/1 -> https://t.me/c/2530641322

        else:  # 对于普通类型。
            if len_parts >= 5:
                # 5个部分时,保留前4个部分(去掉最后一个)。
                result = '/'.join(parts[:4])  # https://t.me/customer/144 -> https://t.me/customer
    else:  # 话题格式化。
        if parts[3] == 'c' and len_parts >= 5:  # 对于/c/类型。
            if len_parts >= 7:
                # 7个部分时,保留前6个部分(去掉最后一个)。
                result = '/'.join(parts[:6])  # https://t.me/c/2495197831/100/200 -> https://t.me/c/2495197831/100
        elif len_parts >= 6:
            # 6个部分时,保留前5个部分(去掉最后一个)。
            result = '/'.join(parts[:5])  # https://t.me/customer/5/1 -> https://t.me/customer/5

    return result if result else link


def parse_referral(link: str) -> tuple:
    """按固定格式"t.me/用户名?start=启动参数"解析链接,返回"用户名"与"启动参数"。"""
    link: str = str(link).strip().split('://')[-1]  # 去掉协议。
    link: str = link.split('/', 1)[-1]  # 去掉域名。
    if '?start=' not in link:
        raise ValueError(_('Unexpected referral link: "{link}"').format(link=link))
    username, start_param = link.split('?start=', 1)
    return username, start_param


class ChatInfo:
    TITLE: dict = {}

    @staticmethod
    def add(chat: Union[pyrogram.types.Chat, None], chat_id: Union[str, int, None] = None) -> None:
        """缓存频道的标题,避免网页面板只显示频道ID。"""
        if chat is None:
            return
        _chat_id: str = str(chat_id if chat_id is not None else getattr(chat, 'id', ''))
        title: str = str(getattr(chat, 'title', '') or getattr(chat, 'first_name', '') or '')
        if _chat_id and title:
            ChatInfo.TITLE[_chat_id] = title

    @staticmethod
    def get(chat_id: Union[str, int, None]) -> str:
        """获取缓存的频道标题,不存在时返回空字符串。"""
        return ChatInfo.TITLE.get(str(chat_id), '')


class ListenTopicFilter(pyrogram.filters.Filter):

    def __init__(self, topic_id: int):
        self.topic_id = topic_id

    async def __call__(self, client: pyrogram.Client, message: pyrogram.types.Message) -> bool:
        link: str = getattr(message, 'link', None)
        if not link:
            return False
        return extract_topic_id_from_message(message) == self.topic_id
