# coding=UTF-8
# Author:Gentlesprite
# Software:PyCharm
# File:create_download_task.py
from typing import Union, Optional

import pyrogram
from pyrogram.errors.exceptions.bad_request_400 import (
    MsgIdInvalid,
    UsernameInvalid,
    ChannelInvalid,
    BotMethodInvalid,
    UsernameNotOccupied,
    ChannelPrivate as ChannelPrivate_400
)
from pyrogram.errors.exceptions.not_acceptable_406 import (
    ChannelPrivate as ChannelPrivate_406
)

from trmd import log
from trmd.language import _
from trmd.types import DownloadTask
from trmd.utils import (
    ChatInfo,
    get_message_by_link
)
from trmd.path_tool import safe_delete
from trmd.enums import (
    LinkType,
    DownloadType,
    DownloadStatus
)


class CreateDownloadTask:
    @DownloadTask.on_create_task
    async def create_download_task(
            self,
            message_ids: Union[pyrogram.types.Message, str],
            retry: Union[dict, None] = None,
            single_link: bool = False,
            with_upload: Union[dict, None] = None,
            diy_download_type: Optional[list] = None,
            owner: Union[int, None] = None,
            album_members: Optional[list] = None,
            album_chat_id: Optional[Union[int, str]] = None
    ) -> dict:
        retry = retry if retry else {'id': -1, 'count': 0}
        diy_download_type = [__ for __ in DownloadType()] if with_upload else diy_download_type
        # 消息对象不可哈希(pyrogram的Object禁用了__hash__),只有链接字符串能作为登记键。
        enqueue_key: Union[str, None] = message_ids if isinstance(message_ids, str) else None
        try:
            if enqueue_key:
                # 解析(含RPC)完成前该链接尚未入队,登记供上传侧媒体组轮询判定"是否还有成员未入队"。
                DownloadTask.PENDING_ENQUEUE.add(enqueue_key)
            if album_members:
                # 媒体组(download_chat):成员已在检索阶段逐个按类型/日期筛选通过,直接整组打包。
                # 不再RPC展开整组(免去展开失败导致整组丢失),也不在下载阶段二次过滤
                # (避免日期失效与实况照片等类型判定与检索阶段不一致)。
                _first = album_members[0]
                meta: dict = {
                    'link_type': LinkType.GROUP if len(album_members) > 1 else LinkType.SINGLE,
                    # 频道ID优先用调用方给的已知值:部分消息的message.chat可能为None,直接取.chat.id会抛AttributeError。
                    'chat_id': album_chat_id if album_chat_id is not None
                    else getattr(getattr(_first, 'chat', None), 'id', None),
                    'message': album_members,
                    'member_num': len(album_members)
                }
                link = _first.link if _first.link else _first.id
            elif isinstance(message_ids, pyrogram.types.Message):
                chat_id = message_ids.chat.id
                meta: dict = {
                    'link_type': LinkType.SINGLE,
                    'chat_id': chat_id,
                    'message': message_ids,
                    'member_num': 1
                }
                link = retry.get('link') or (message_ids.link if message_ids.link else message_ids.id)
            else:
                meta: dict = await get_message_by_link(
                    client=self.client,
                    link=message_ids,
                    single_link=single_link
                )
                link = message_ids

            link_type, chat_id, message, member_num = meta.values()
            if str(chat_id) in ('me', 'self'):
                chat_id = self.my_id or chat_id  # 归一化me/self。
            task: DownloadTask = DownloadTask.get_or_create(link)
            # 创建任务时即锁定归属者,且每次请求都刷新为当前请求者,
            # 避免同一链接被不同用户先后下载时沿用首个用户的owner、通知发错人。
            if owner is not None:
                task.owner = owner
            task.chat_id = chat_id
            # link_type与member_num都是链接自身属性,重试时会按message重算为SINGLE,
            # 覆盖将导致媒体组被标为单文件、member_num膨胀使完成通知不触发,故只在首次拉取(非重试)时赋值。
            if retry.get('count', 0) == 0:
                task.link_type = link_type
                task.member_num = member_num
            # 首次创建任务时锁定重试上限,同一link的重试复用该实例,因此运行中修改配置不会让正在重试的任务按新上限被判死;新任务仍按当时的配置值锁定。
            if not task.max_retry:
                task.max_retry = self.user_config.max_download_retries
            # 整组打包时message是列表,取首条成员登记频道信息。
            ChatInfo.add(chat=getattr(album_members[0] if album_members else message, 'chat', None), chat_id=chat_id)
            DownloadTask.add_item(
                link=link,
                chat_id=chat_id,
                message=message,
                link_type=task.link_type,
                retry=retry,
                with_upload=with_upload,
                diy_download_type=diy_download_type
            )
            return {
                'chat_id': chat_id,
                'member_num': member_num,
                'link_type': link_type,
                'status': DownloadStatus.DOWNLOADING,
                'e_code': None
            }
        except UnicodeEncodeError as e:
            return {
                'chat_id': None,
                'member_num': 0,
                'link_type': None,
                'status': DownloadStatus.FAILURE,
                'e_code': {
                    'all_member': str(e),
                    'error_msg':
                        _('Channel title contains special characters; download from the terminal')
                }
            }
        except MsgIdInvalid as e:
            return {
                'chat_id': None,
                'member_num': 0,
                'link_type': None,
                'status': DownloadStatus.FAILURE,
                'e_code': {
                    'all_member': str(e),
                    'error_msg':
                        _('Message does not exist, possibly deleted')
                }
            }
        except UsernameInvalid as e:
            return {
                'chat_id': None,
                'member_num': 0,
                'link_type': None,
                'status': DownloadStatus.FAILURE,
                'e_code': {
                    'all_member': str(e),
                    'error_msg':
                        _('Invalid channel username; the channel username in this link may have changed or the channel may have been dissolved')
                }
            }
        except ChannelInvalid as e:
            return {
                'chat_id': None,
                'member_num': 0,
                'link_type': None,
                'status': DownloadStatus.FAILURE,
                'e_code': {
                    'all_member': str(e),
                    'error_msg':
                        _('The channel may be private or a topic channel; join it with the current account and retry')
                }
            }
        except ChannelPrivate_400 as e:
            return {
                'chat_id': None,
                'member_num': 0,
                'link_type': None,
                'status': DownloadStatus.FAILURE,
                'e_code': {
                    'all_member': str(e),
                    'error_msg':
                        _('The channel may be private or a topic channel, and the current account may have left it; join it with the current account and retry')
                }
            }
        except ChannelPrivate_406 as e:  # noqa.
            return {
                'chat_id': None,
                'member_num': 0,
                'link_type': None,
                'status': DownloadStatus.FAILURE,
                'e_code': {
                    'all_member': str(e),
                    'error_msg':
                        _('The channel is private and cannot be accessed')
                }
            }
        except BotMethodInvalid as e:
            res: bool = safe_delete(file_p_d=self.user_config.work_directory)
            error_msg: str = _('Old session file deleted') if res else _(
                'Please manually delete the session directory: "{session_directory}".').format(
                session_directory=self.user_config.work_directory)
            return {
                'chat_id': None,
                'member_num': 0,
                'link_type': None,
                'status': DownloadStatus.FAILURE,
                'e_code': {
                    'all_member': str(e),
                    'error_msg': _(
                        'Detected the main account logged in via 「bot_token」, {error}, '
                        'restart the software and log in again via 「phone number」').format(
                        error=error_msg)
                }
            }
        except ValueError as e:
            return {
                'chat_id': None,
                'member_num': 0,
                'link_type': None,
                'status': DownloadStatus.FAILURE,
                'e_code': {
                    'all_member': str(e),
                    'error_msg': _('No valid link found')
                }
            }
        except UsernameNotOccupied as e:
            return {
                'chat_id': None,
                'member_num': 0,
                'link_type': None,
                'status': DownloadStatus.FAILURE,
                'e_code': {
                    'all_member': str(e), 'error_msg': _('Channel does not exist')
                }
            }
        except Exception as e:
            log.exception(e)
            return {
                'chat_id': None,
                'member_num': 0,
                'link_type': None,
                'status': DownloadStatus.FAILURE,
                'e_code': {
                    'all_member': str(e),
                    'error_msg': _('Unhandled error')
                }
            }
        finally:
            if enqueue_key:
                # 无论解析成功、失败还是重试,入队后立即移除登记,杜绝残留导致媒体组永久等待。
                DownloadTask.PENDING_ENQUEUE.discard(enqueue_key)
