# coding=UTF-8
# Author:Gentlesprite
# Software:PyCharm
# File:message.py
import os
import json

from typing import (
    List,
    Union,
    Optional
)

import pyrogram

from pyrogram import raw

from trmd import log
from trmd.language import _
from trmd.enums import (
    DownloadType,
    SaveDirectoryPrefix
)


def extract_message_text(message: pyrogram.types.Message) -> str:
    """从消息提取纯文本,兼容普通消息与富文本消息。"""
    if message is None:
        return ''
    if message.text:
        return message.text
    rich_message = getattr(message, 'rich_message', None)
    if rich_message is None:
        return ''
    parts = []
    for block in rich_message.blocks:
        chunks = []
        stack = [(block, False)]
        while stack:
            _value, wrap_backtick = stack.pop()
            if _value is None:
                continue
            if isinstance(_value, str):
                chunks.append(f'`{_value}`' if wrap_backtick else _value)
            elif isinstance(_value, list):
                stack.extend((item, wrap_backtick) for item in reversed(_value))
            elif isinstance(_value, pyrogram.types.RichTextCode):
                stack.append((_value.text, True))
            else:
                text = getattr(_value, 'text', None)
                if text is not None:
                    stack.append((text, wrap_backtick))
        parts.append(''.join(chunks))
    return '\n'.join(part for part in parts if part).strip()


async def safe_delete_message(message: pyrogram.types.Message) -> bool:
    try:
        await message.delete()
        return True
    except Exception:  # noqa.
        return False


async def collect_message_id(
        message: pyrogram.types.Message,
        save_directory: str,
        cache: dict
) -> Union[list, None]:
    """预取媒体组成员id列表并写入缓存。

    仅当保存路径模板含%MESSAGE_ID%或%MESSAGE_ID_WITH_ENTITIES%通配符且消息属于媒体组时,才发起异步的
    message.get_media_group();结果以media_group_id为键存入cache,供下载阶段
    的 env_save_directory 同步读取,避免同步方法里await协程这一根本矛盾。
    缓存命中则直接返回,避免同组每条消息各发一次 RPC。
    路径不含通配符或消息非媒体组时返回None,不触碰cache。
    """
    if (SaveDirectoryPrefix.MESSAGE_ID not in save_directory
            and SaveDirectoryPrefix.MESSAGE_ID_WITH_ENTITIES not in save_directory):
        return None
    media_group_id = getattr(message, 'media_group_id', None)
    if not media_group_id:
        return None
    group_ids = cache.get(media_group_id)
    if group_ids is not None:
        return group_ids
    try:
        group = await message.get_media_group()
    except Exception as e:  # noqa: BLE001 预取失败(如FloodWait/超时)不影响主流程,错误不往外抛。
        log.warning(_('Failed to prefetch media group member IDs due to "{error}"').format(error=e))
        group = None
    group_ids = [m.id for m in group if getattr(m, 'id', None) is not None] if group else []
    cache[media_group_id] = group_ids
    if len(cache) > 500:
        cache.clear()
    return group_ids


def save_message_entities(
        message: pyrogram.types.Message,
        save_directory: str,
        media_group_cache: Optional[dict] = None
) -> None:
    """将消息文本与格式化实体序列化为 JSON 落盘,供 %MESSAGE_ID_WITH_ENTITIES% 使用。

    文件名规则:媒体组以 media_group_id 缓存的成员 id 列表取 min-max 区间(与保存目录名一致,
    每组仅一份);单条消息用 message.id。文件名形如 "{key}_entities.json",与媒体文件区分。
    媒体消息取 caption,纯文本消息取 text;实体按 pyrogram raw 的 to_dict() 形态输出
    (与 text.json 样例一致)。无文本且无实体(如纯媒体无 caption)时跳过,避免产生空文件。
    """
    caption = getattr(message, 'caption', None)
    text = caption if caption is not None else getattr(message, 'text', None)
    entities = (message.caption_entities if caption is not None
                else getattr(message, 'entities', None)) or []
    if not (text or entities):
        return  # 纯媒体无 caption,不落盘。
    media_group_id = getattr(message, 'media_group_id', None)
    try:
        if media_group_id and media_group_cache:
            group_ids = media_group_cache.get(media_group_id)
            entity_key = f'{min(group_ids)}-{max(group_ids)}' if group_ids else str(media_group_id)
        else:
            entity_key = str(message.id)
        data = {
            'message': text or '',
            'entities': [message_entity_to_dict(e) for e in entities],
        }
        file_path = os.path.join(save_directory, f'{entity_key}_entities.json')
        with open(file_path, 'w', encoding='UTF-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=2, default=str)
    except Exception as e:  # noqa: BLE001 实体落盘失败绝不影响下载主流程,错误不往外抛。
        log.warning(_('Failed to save message entity JSON due to "{error}"').format(error=e))


def message_entity_to_dict(entity) -> dict:
    """将pyrogram.types.MessageEntity转为raw to_dict()形态。"""
    _raw = getattr(entity.type, 'value', None)  # kurigram下entity.type.value即raw类型类。
    d = {
        '_': getattr(_raw, 'QUALNAME', None) or f'types.{getattr(_raw, "__name__", entity.type)}',
        'offset': entity.offset,
        'length': entity.length,
    }
    for key in ('url', 'user', 'language', 'custom_emoji_id', 'expandable', 'unix_time', 'date_time_format'):
        val = getattr(entity, key, None)
        if val is not None:
            d[key] = val.to_dict() if hasattr(val, 'to_dict') else val
    return d


async def delete_own_message(
        client: pyrogram.Client,
        result: Union[
            pyrogram.types.Message,
            raw.types.UpdateShortSentMessage,
            raw.types.UpdateShort,
            raw.types.Updates
        ],
        random_id: int = 0
) -> bool:
    try:
        message_id: int = 0
        updates: list = []
        if isinstance(result, pyrogram.types.Message):
            message_id = result.id
        elif isinstance(result, raw.types.UpdateShortSentMessage) and getattr(result, 'out', False):
            message_id = result.id
        elif isinstance(result, raw.types.UpdateShort):
            updates: list = [result.update]
        elif isinstance(result, raw.types.Updates):
            updates: list = list(result.updates)
        for update in updates:
            # StartBot返回的是Updates组合类型,自己发出的消息id由UpdateMessageID按random_id给出。
            if isinstance(update, raw.types.UpdateMessageID):
                if not random_id or update.random_id == random_id:
                    message_id = update.id
                    break
            if isinstance(update, raw.types.UpdateNewMessage) and getattr(update.message, 'out', False):
                message_id = getattr(update.message, 'id', 0)
                break
        if not message_id:  # 服务端未生成自己的消息时无可删除内容。
            return False
        await client.invoke(
            raw.functions.messages.DeleteMessages(id=[message_id], revoke=False)
        )
        return True
    except Exception:  # noqa.
        return False


def get_message_dtype(message, download_type: Optional[list] = None) -> Union[str, None]:
    """判定消息的媒体类型,实况照片是否优先取决于下载配置。"""
    if getattr(message, DownloadType.LIVE_PHOTO, None):
        # 实况照片消息同时含照片与视频:配置了实况照片则优先,否则退回按普通照片处理。
        if download_type is None or DownloadType.LIVE_PHOTO in download_type:
            return DownloadType.LIVE_PHOTO
        if DownloadType.PHOTO in download_type:
            return DownloadType.PHOTO
        return DownloadType.LIVE_PHOTO  # 配置不含实况图片和图片时,仍返回实况图片类型,以便正确显示跳过提示。
    for dtype in DownloadType():
        if dtype != DownloadType.LIVE_PHOTO and getattr(message, dtype, None):
            return dtype
    return None
