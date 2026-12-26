# coding=UTF-8
# Author:Gentlesprite
# Software:PyCharm
# File:download_chat.py
import asyncio

from typing import Union

import pyrogram
from pyrogram.errors import (
    FloodWait,
    FloodPremiumWait
)
from pyrogram.errors.exceptions.bad_request_400 import MsgIdInvalid
from pyrogram.errors.exceptions.bad_request_400 import MessageNotModified

from trmd import log
from trmd.language import _
from trmd.methods.keyboard import KeyboardMethods
from trmd.filter import Filter
from trmd.notice import NoticeHub
from trmd.stdio import ConnectionStatus
from trmd.utils import (
    rich_text,
    extract_message_text,
    flip_emoji
)
from trmd.enums import (
    Emoji,
    BotButton,
    DownloadType,
    KeywordFilter,
    BotCallbackText,
    DateRangeFilter,
    DownloadTypeFilter
)


class DownloadChat:
    async def download_chat(
            self,
            chat_id: str,
            callback_query: pyrogram.types.CallbackQuery
    ) -> Union[list, None]:
        async def _progress(
                _text: str,
                _entities: Union[list, None],
                _button_blocks: list
        ) -> Union[pyrogram.types.Message, None]:
            while True:
                try:
                    return await callback_query.message.edit_text(
                        rich_message=pyrogram.types.InputRichMessage(
                            blocks=[
                                pyrogram.types.InputRichBlockParagraph(text=rich_text(_text)),
                                *_button_blocks
                            ],
                            skip_entity_detection=True
                        )
                    )
                except MessageNotModified:
                    return callback_query.message  # 文本本就相同,属良性no-op,按成功处理使外层照常更新时间戳,避免忙等重试。
                except (FloodWait, FloodPremiumWait) as _e:
                    _amount = _e.value
                    ConnectionStatus.enter_flood(
                        _('[{client_name}] Too many requests to edit the message, wait {seconds} seconds before continuing.').format(
                            client_name=self.client.name,
                            seconds=_amount
                        )
                    )
                    await asyncio.sleep(_amount)
                    ConnectionStatus.leave_flood()
                except Exception as _e:
                    log.info(
                        _('During the /download_chat command, failed to update the progress message, skipped this update due to "{error}"').format(
                            error=_e
                        ))
                    return

        origin_callback_query_text: str = extract_message_text(callback_query.message)
        _setup_text = _(
            '{text}\n⏳ Scanning all matching messages in this channel, please wait.\n💡 Ignore the frequent request warnings in the terminal, they do not affect the download.').format(
            text=origin_callback_query_text
        )
        cq = await _progress(
            _text=_setup_text,
            _entities=callback_query.message.entities,
            _button_blocks=KeyboardMethods.single_button(
                text=BotButton.RETRIEVE_MESSAGE,
                callback_data=BotCallbackText.NULL
            )
        )
        # _progress通用异常时返回None,此处回退到意图发出的setup文案(而非消息对象),避免callback_query_text退化成编辑前的原始文案,保证后续进度消息拼接一致。
        callback_query_text: str = extract_message_text(cq) if cq is not None else _setup_text
        last_displayed_count: int = -1  # 记录上次显示的数量,初始化为-1确保第一次一定更新。
        search_icon: str = '🔎'  # 检索阶段的放大镜图标,仅在匹配数实际增长时于🔎/🔍间翻转。
        last_update_time: float = 0  # 记录上次更新的时间戳。
        update_interval: float = 5.0  # 基准更新间隔(秒),各阶段按实时计数每满1百条放大一档,上限600秒。

        try:
            _filter = Filter()
            download_chat_filter: Union[dict, None] = None
            for i in self.download_chat_filter:
                if chat_id == i:
                    download_chat_filter = self.download_chat_filter.get(chat_id)
            if not download_chat_filter:
                return None
            if not isinstance(download_chat_filter, dict):
                return None
            # chat_id可能是整数(私密频道链接解析为int)或字符串(公开频道用户名),统一按字符串前缀判断。
            chat_id: Union[str, int] = int(chat_id) if str(chat_id).startswith('-') else chat_id
            date_filter: DateRangeFilter = download_chat_filter.get('date_range')
            start_date = date_filter.start_date
            end_date = date_filter.end_date
            download_type: DownloadTypeFilter = download_chat_filter.get('download_type')
            keyword_filter: KeywordFilter = download_chat_filter.get('keyword', KeywordFilter())
            match_file_name: bool = keyword_filter.match_file_name
            case_sensitive: bool = keyword_filter.case_sensitive
            match_caption: bool = keyword_filter.match_caption
            include_comment: bool = download_chat_filter.get('comment', False)
            topic: dict = download_chat_filter.get('topic', {})
            excluded_topics: set = {topic_key.split('(')[0] for topic_key, status in topic.items() if not status}
            # 归属者取点击"开始下载"按钮的人(callback_query 发起者即命令发起者,私聊场景下一致),
            # 无需在 filter 配置里额外存 owner。
            owner = callback_query.from_user.id
            # 登记创建者显示名,使本命令产生的通知与其它入口显示一致。
            NoticeHub.add_owner(owner=owner, user=callback_query.from_user)
            active_keywords = [k for k, v in keyword_filter.keyword.items() if v]
            diy_download_type: list = [__ for __ in DownloadType()]  # 检索阶段即时创建下载任务共用,提前构造避免第三阶段重复定义。
            instant_album_groups: set = set()  # 已即时创建过任务的media_group_id,避免遍历结束后的补建循环重复创建。
            links: list = []
            # 第一阶段,收集匹配的消息。
            messages_to_download = []
            matched_message_ids: set = set()  # 已处理过的(chat_id, message_id),含被类型/日期过滤掉但已判定过的成员,避免媒体组展开后重复处理。
            media_group_matched: set = set()  # 已展开过的media_group_id,避免对同一媒体组重复调用get_media_group。
            media_group_added: set = set()  # 已入选的media_group_id:媒体组整组只占一条链接,避免同一相册被拆成多条链接。
            album_members: dict = {}  # media_group_id -> 该组已按类型/日期逐个筛选通过的成员;下发时整组打包,不再RPC展开。
            matched_file_count: int = 0  # 实际选中的媒体(文件)数,媒体组按成员计,用于检索进度显示。
            media_group_thread_id: dict = {}  # 媒体组评论区所在的首条成员(最小message id)id,供第二阶段检索评论区时使用。
            extra_comment_ids: set = set()  # 被类型过滤掉但评论区有内容的消息 id(非媒体组),需单独扫描其评论。
            downloaded_message_ids: set = set()  # 已进入下载列表的消息(chat_id, message_id),用于快速判断消息是否因类型被过滤。
            search_icon = flip_emoji(search_icon, advanced=True, emoji=Emoji.SEARCH)  # 首次展示检索进度,翻转一次放大镜图标。
            await _progress(
                _text=_('{text}\n{icon}Searching messages, {count} messages matched.').format(
                    text=callback_query_text,
                    icon=search_icon,
                    count=0
                ),
                _entities=callback_query.message.entities,
                _button_blocks=KeyboardMethods.single_button(
                    text=BotButton.RETRIEVE_MESSAGE,
                    callback_data=BotCallbackText.NULL)
            )
            async for message in self.client.get_chat_history(
                    chat_id=chat_id,
                    reverse=True
            ):
                # 论坛消息按话题id收窄,未关闭任何话题时不做干预,后续过滤与媒体组逻辑原样生效。
                if excluded_topics and str(getattr(message, 'message_thread_id', None) or 1) in excluded_topics:
                    continue
                # 极少数消息(匿名发送/from_id缺失等)解析不出来源chat,与create_download_task中"部分消息的message.chat可能为None"是同一现象;直接跳过,避免整个检索崩溃。
                if message.chat is None:
                    log.info(
                        _('During the /download_chat command, skipped a message whose channel could not be resolved (ID: {message_id}).').format(
                            message_id=getattr(message, 'id', _('Unknown'))
                        ))
                    continue
                msg_key = (message.chat.id, message.id)
                # 已处理过的消息(含媒体组被整体展开的成员)直接跳过,避免重复。
                if msg_key in matched_message_ids:
                    continue
                # 关键词/日期命中即选中该消息(不要求类型:媒体组内成员类型可能不同,关键词只挂在首条caption上,命中即代表整组命中)。
                # 开启match_file_name时,无caption的消息也会按媒体文件名匹配关键词。
                if not (
                        _filter.date_range(message, start_date, end_date) and
                        _filter.keyword_filter(message, active_keywords, match_file_name, case_sensitive, match_caption)
                ):
                    continue
                # 命中关键词的消息自身先按类型筛选。
                if _filter.dtype(message, download_type):
                    matched_file_count += 1
                    group_id = getattr(message, 'media_group_id', None)
                    if group_id is None:
                        messages_to_download.append(message)
                        downloaded_message_ids.add(msg_key)
                        # 单条消息命中即创建下载任务,边检索边下发,无需等全部检索完成。
                        await self.create_download_task(
                            message_ids=message,
                            single_link=True,
                            diy_download_type=diy_download_type,
                            owner=owner,
                            album_chat_id=chat_id
                        )
                    else:
                        # 媒体组:成员仍逐个按类型/日期筛选后归入该组,整组只占一条链接。
                        album_members.setdefault(group_id, []).append(message)
                        if group_id not in media_group_added:
                            media_group_added.add(group_id)
                            messages_to_download.append(message)
                            downloaded_message_ids.add(msg_key)
                matched_message_ids.add(msg_key)
                # 命中且属于媒体组 → 主动拉取整组,组内每个成员再各自按类型/日期独立筛选,不再依赖遍历顺序,也不会因首条成员被类型过滤而丢失整组,更不会跳过成员的类型筛选。
                # 无关键词且未开启评论区时,整组各成员会经遍历各自命中,无需RPC展开。
                # 此处累计(窗口内)首条(最小id)成员id;开启评论区时需绝对首条作锚点,改走下方get_media_group,故此处跳过。
                if getattr(message, 'media_group_id', None) and not active_keywords and not include_comment:
                    media_group_thread_id[message.media_group_id] = min(
                        media_group_thread_id.get(message.media_group_id, message.id),
                        message.id
                    )
                if message.media_group_id and message.media_group_id not in media_group_matched:
                    # 有关键词(命中成员未必是组内首个)或开启评论区(需绝对首条成员id作评论锚点)时,才RPC展开整组,否则走下方遍历快路径。
                    if active_keywords or include_comment:
                        while True:
                            try:
                                group_members = await message.get_media_group()
                                break
                            except (ValueError, AttributeError, MsgIdInvalid):
                                group_members = []
                                break
                            except (FloodWait, FloodPremiumWait) as e:
                                amount = e.value
                                ConnectionStatus.enter_flood(
                                    _('[{client_name}] Too many requests to get media group messages, wait {seconds} seconds before continuing.').format(
                                        client_name=self.client.name,
                                        seconds=amount
                                    )
                                )
                                await asyncio.sleep(amount)
                                ConnectionStatus.leave_flood()
                        if group_members:
                            # 获取成功才标记该组已处理,失败则不标记,使同组其它命中成员可重试。
                            media_group_matched.add(message.media_group_id)
                            # 记录媒体组评论区所在的首条成员id(最小message id),评论区挂在首条成员上,而非组内任意成员,供第二阶段检索评论区时作为依据。
                            media_group_thread_id[message.media_group_id] = min(
                                m.id for m in group_members
                            )
                        else:
                            # 获取媒体组失败(消息已失效/无评论区等),该组除已命中的首条成员外无法补齐,记日志避免静默丢失。
                            log.warning(
                                _('While running /download_chat, failed to fetch the media group (message ID: {message_id}); other members of this group may not be downloaded.').format(
                                    message_id=message.id
                                ))
                        for member in group_members:
                            # 同上:媒体组成员也可能解析不出chat,跳过避免整个检索崩溃。
                            if member.chat is None:
                                log.info(
                                    _('During the /download_chat command, skipped a media group member whose channel could not be resolved (ID: {message_id}).').format(
                                        message_id=getattr(member, 'id', _('Unknown'))
                                    ))
                                continue
                            member_key = (member.chat.id, member.id)
                            if member_key in matched_message_ids:
                                continue
                            # 组内成员按类型/日期各自筛选(关键词已在组层面满足),只下载符合条件者。
                            if _filter.date_range(
                                    member,
                                    start_date,
                                    end_date
                            ) and _filter.dtype(
                                member,
                                download_type
                            ):
                                matched_file_count += 1
                                # 同上:成员逐个按类型/日期筛选后归入该组,整组只占一条链接。
                                member_group_id = getattr(member, 'media_group_id', None)
                                if member_group_id is None:
                                    messages_to_download.append(member)
                                else:
                                    album_members.setdefault(member_group_id, []).append(member)
                                    if member_group_id not in media_group_added:
                                        media_group_added.add(member_group_id)
                                        messages_to_download.append(member)
                            matched_message_ids.add(member_key)
                        # 慢路径媒体组:RPC展开并逐个筛选完成后,album_members中的成员即最终下载列表,立即整组创建任务。
                        # 展开失败(group_members为空)时不创建,交由遍历结束后的补建循环兜底,避免同组重试展开成功后重复创建。
                        if group_members and message.media_group_id not in instant_album_groups:
                            instant_group_members = album_members.get(message.media_group_id)
                            if instant_group_members:
                                instant_album_groups.add(message.media_group_id)
                                await self.create_download_task(
                                    message_ids=instant_group_members[0],
                                    single_link=True,
                                    diy_download_type=diy_download_type,
                                    owner=owner,
                                    album_members=instant_group_members,
                                    album_chat_id=chat_id
                                )
                    else:
                        # 无关键词:整组由各成员遍历命中补全,无需RPC展开,仅标记该组已处理。
                        media_group_matched.add(message.media_group_id)
                # 评论区检索与消息自身类型无关,自身类型被关闭(未进下载列表)但评论区有内容的消息,仍需扫描其评论。
                # 仅当确有评论时才记录,避免对无评论消息发起无谓RPC。
                # 判断依据是原始Message的replies字段(MessageReplies.replies为评论数),该字段来自get_chat_history响应,无需额外RPC。媒体组由首条成员逻辑统一处理,此处跳过。
                if include_comment and not getattr(message, 'media_group_id', None):
                    if msg_key not in downloaded_message_ids:
                        _raw = getattr(message, 'raw', None)
                        _rep = getattr(_raw, 'replies', None) if _raw is not None else None
                        if _rep is not None and getattr(_rep, 'replies', 0) > 0:
                            extra_comment_ids.add(message.id)
                # 使用时间节流机制,只在指定时间间隔后才更新,避免频繁API调用。
                current_time = asyncio.get_event_loop().time()
                current_count = matched_file_count  # 按实际选中的媒体(文件)数显示,媒体组按成员计。
                # 已匹配数越多检索耗时越长,每满1百条将编辑间隔放大一档,降低长任务编辑消息的FloodWait风险。
                count_scale: int = max(1, (current_count + 99) // 100)
                if current_time - last_update_time >= min(update_interval * count_scale, 600.0):
                    search_icon = flip_emoji(
                        search_icon,
                        advanced=current_count > last_displayed_count,
                        emoji=Emoji.SEARCH
                    )
                    await _progress(
                        _text=_('{text}\n{icon}Searching messages, {count} messages matched.').format(
                            text=callback_query_text,
                            icon=search_icon,
                            count=current_count
                        ),
                        _entities=callback_query.message.entities,
                        _button_blocks=KeyboardMethods.single_button(
                            text=BotButton.RETRIEVE_MESSAGE,
                            callback_data=BotCallbackText.NULL)
                    )
                    last_displayed_count = current_count
                    last_update_time = current_time
            # 确保最后一次更新显示正确的消息数量。
            final_count = matched_file_count
            if final_count != last_displayed_count:
                search_icon = flip_emoji(
                    search_icon,
                    advanced=final_count > last_displayed_count,
                    emoji=Emoji.SEARCH
                )
                await _progress(
                    _text=_('{text}\n{icon}Searching messages, {count} messages matched.').format(
                        text=callback_query_text,
                        icon=search_icon,
                        count=final_count
                    ),
                    _entities=callback_query.message.entities,
                    _button_blocks=KeyboardMethods.single_button(
                        text=BotButton.RETRIEVE_MESSAGE,
                        callback_data=BotCallbackText.NULL)
                )
            if not messages_to_download:
                await _progress(
                    _text=_('{text}\n❎ No matching messages found.').format(
                        text=extract_message_text(callback_query.message)
                    ),
                    _entities=callback_query.message.entities,
                    _button_blocks=KeyboardMethods.single_button(
                        text=BotButton.TASK_CANCEL,
                        callback_data=BotCallbackText.NULL
                    )

                )
                # 零匹配属于任务正常结束,返回空列表让调用方清理频道配置与用户指针。
                return []
            # 快路径媒体组(无关键词且未开评论区):成员随遍历逐条归组,遍历结束后album_members才完整,此处统一补建;
            # 慢路径中展开失败的组同样在此兜底;已即时创建过的组跳过,避免重复创建。
            for group_id in media_group_added:
                if group_id in instant_album_groups:
                    continue
                pending_group_members = album_members.get(group_id)
                if pending_group_members:
                    instant_album_groups.add(group_id)
                    await self.create_download_task(
                        message_ids=pending_group_members[0],
                        single_link=True,
                        diy_download_type=diy_download_type,
                        owner=owner,
                        album_members=pending_group_members,
                        album_chat_id=chat_id
                    )
            message_count: int = len(messages_to_download)
            last_displayed_comment_count: int = -1  # 记录上次显示的评论数量,初始化为-1确保第一次一定更新。
            last_comment_update_time: float = 0  # 记录上次评论更新的时间戳。
            processed_message_count: int = 0  # 记录已处理的消息数量。
            comment_fetched_groups: set = set()  # 已检索过评论区的媒体组,避免对同一组的每条成员重复调用 get_discussion_replies。
            # 第二阶段,对匹配的消息进行处理，获取评论区。
            if include_comment:
                search_icon = flip_emoji(search_icon, advanced=True, emoji=Emoji.SEARCH)  # 首次展示评论区检索进度,翻转一次放大镜图标。
                await _progress(
                    _text=_('{text}\n{icon}Searching comments, {count} comments matched.').format(
                        text=callback_query_text,
                        icon=search_icon,
                        count=0
                    ),
                    _entities=callback_query.message.entities,
                    _button_blocks=KeyboardMethods.single_button(
                        text=BotButton.RETRIEVE_COMMENT,
                        callback_data=BotCallbackText.NULL)
                )
            # 用"链接在links中的下标"作键,不能用Message对象:pyrogram的Object显式声明__hash__=None,Message不可哈希。
            group_members_by_index: dict = {}
            for message in messages_to_download:
                message_link = message.link if message.link else message
                group_id = getattr(message, 'media_group_id', None)
                if group_id is not None and group_id in album_members:
                    group_members_by_index[len(links)] = album_members[group_id]
                links.append(message_link)
                processed_message_count += 1
                if not include_comment:
                    continue
                # 媒体组内仅对首条成员检索评论区,其余成员没有独立评论区,调用必抛,MsgIdInvalid(已被捕获),徒增RPC调用,且同组评论会被重复入库。
                # 媒体组的评论区挂在组内首条(最小 message id)成员上,而非当前成员,故以展开时记录的首条成员 id 作为检索依据,避免移除该成员类型后漏抓评论。
                thread_id = message.id
                if getattr(message, 'media_group_id', None):
                    if message.media_group_id in comment_fetched_groups:
                        continue
                    comment_fetched_groups.add(message.media_group_id)
                    thread_id = media_group_thread_id.get(message.media_group_id, message.id)
                # 检查并获取评论区。links_mark记录本次检索前的链接数量,FloodWait重试时回滚该位置之后的评论,避免重复入库。
                links_mark = len(links)
                while True:
                    try:
                        async for comment in self.client.get_discussion_replies(
                                chat_id=chat_id,
                                message_id=thread_id
                        ):
                            # 根据用户设置的download_type过滤评论中的媒体,但不过滤具体时间。
                            if not _filter.dtype(comment, download_type):
                                continue
                            comment_link = comment.link if comment.link else comment
                            links.append(comment_link)
                            # 使用时间节流机制,只在指定时间间隔后才更新,避免频繁API调用。
                            current_time = asyncio.get_event_loop().time()
                            # 计算评论数量,总链接数减去已处理的消息数。
                            current_comment_count = len(links) - processed_message_count
                            # 已匹配评论越多检索耗时越长,每满1百条将编辑间隔放大一档,降低长任务编辑消息的FloodWait风险。
                            count_scale: int = max(1, (current_comment_count + 99) // 100)
                            if current_time - last_comment_update_time >= min(update_interval * count_scale, 600.0):
                                search_icon = flip_emoji(
                                    search_icon,
                                    advanced=current_comment_count > last_displayed_comment_count,
                                    emoji=Emoji.SEARCH
                                )
                                await _progress(
                                    _text=_('{text}\n{icon}Searching comments, {count} comments matched.').format(
                                        text=callback_query_text,
                                        icon=search_icon,
                                        count=current_comment_count
                                    ),
                                    _entities=callback_query.message.entities,
                                    _button_blocks=KeyboardMethods.single_button(
                                        text=BotButton.RETRIEVE_COMMENT,
                                        callback_data=BotCallbackText.NULL)
                                )
                                last_displayed_comment_count = current_comment_count
                                last_comment_update_time = current_time
                        break
                    except (ValueError, AttributeError, MsgIdInvalid):
                        break  # 消息没有评论区或消息ID无效，跳过。
                    except (FloodWait, FloodPremiumWait) as e:
                        amount = e.value
                        ConnectionStatus.enter_flood(
                            _('[{client_name}] Too many requests to get comments, wait {seconds} seconds before continuing.').format(
                                client_name=self.client.name,
                                seconds=amount
                            )
                        )
                        await asyncio.sleep(amount)
                        ConnectionStatus.leave_flood()
                        del links[links_mark:]  # 回滚本次已收集的评论,重试时重新收集。
            # 扫描被类型过滤掉但评论区有内容的消息(例如视频被关闭,但其评论区含图片)。
            if include_comment:
                for source_id in extra_comment_ids:
                    # links_mark记录本次检索前的链接数量,FloodWait重试时回滚该位置之后的评论,避免重复入库。
                    links_mark = len(links)
                    while True:
                        try:
                            async for comment in self.client.get_discussion_replies(
                                    chat_id=chat_id,
                                    message_id=source_id
                            ):
                                # 根据用户设置的download_type过滤评论中的媒体,但不过滤具体时间。
                                if not _filter.dtype(comment, download_type):
                                    continue
                                comment_link = comment.link if comment.link else comment
                                links.append(comment_link)
                                # 使用时间节流机制,只在指定时间间隔后才更新,避免频繁API调用。
                                current_time = asyncio.get_event_loop().time()
                                # 计算评论数量,总链接数减去已处理的消息数。
                                current_comment_count = len(links) - processed_message_count
                                # 已匹配评论越多检索耗时越长,每满1百条将编辑间隔放大一档,降低长任务编辑消息的FloodWait风险。
                                count_scale: int = max(1, (current_comment_count + 99) // 100)
                                if current_time - last_comment_update_time >= min(update_interval * count_scale, 600.0):
                                    search_icon = flip_emoji(
                                        search_icon,
                                        advanced=current_comment_count > last_displayed_comment_count,
                                        emoji=Emoji.SEARCH
                                    )
                                    await _progress(
                                        _text=_('{text}\n{icon}Searching comments, {count} comments matched.').format(
                                            text=callback_query_text,
                                            icon=search_icon,
                                            count=current_comment_count
                                        ),
                                        _entities=callback_query.message.entities,
                                        _button_blocks=KeyboardMethods.single_button(
                                            text=BotButton.RETRIEVE_COMMENT,
                                            callback_data=BotCallbackText.NULL)
                                    )
                                    last_displayed_comment_count = current_comment_count
                                    last_comment_update_time = current_time
                            break
                        except (ValueError, AttributeError, MsgIdInvalid):
                            break  # 消息没有评论区或消息ID无效，跳过。
                        except (FloodWait, FloodPremiumWait) as e:
                            amount = e.value
                            ConnectionStatus.enter_flood(
                                _('[{client_name}] Too many requests to get comments, wait {seconds} seconds before continuing.').format(
                                    client_name=self.client.name,
                                    seconds=amount
                                )
                            )
                            await asyncio.sleep(amount)
                            ConnectionStatus.leave_flood()
                            del links[links_mark:]  # 回滚本次已收集的评论,重试时重新收集。
            # 确保最后一次更新显示正确的评论数量。
            if include_comment:
                final_comment_count = len(links) - message_count
                if final_comment_count != last_displayed_comment_count:
                    search_icon = flip_emoji(
                        search_icon,
                        advanced=final_comment_count > last_displayed_comment_count,
                        emoji=Emoji.SEARCH
                    )
                    await _progress(
                        _text=_('{text}\n{icon}Searching comments, {count} comments matched.').format(
                            text=callback_query_text,
                            icon=search_icon,
                            count=final_comment_count
                        ),
                        _entities=callback_query.message.entities,
                        _button_blocks=KeyboardMethods.single_button(
                            text=BotButton.RETRIEVE_COMMENT,
                            callback_data=BotCallbackText.NULL)
                    )
            comment_count: int = (len(links) - message_count) if include_comment else 0
            total_count: int = message_count + comment_count
            # 消息任务已在检索阶段即时创建,此处从消息数起算,只负责分配评论区任务。
            assigned_count: int = message_count
            last_progress_update_time: float = 0  # 记录上次分配任务更新的时间戳。
            sandglass: str = '⏳'  # 当前沙漏图标,仅在分配进度实际增长时切换,避免无意义的频繁翻转。
            last_assigned_count: int = -1  # 记录上次编辑时的已分配数,用于判断分配进度是否实际增长。
            for index, link in enumerate(links):
                # 消息部分(前message_count条链接)已在第一阶段即时创建任务,跳过,只为评论区创建。
                if index < message_count:
                    continue
                if assigned_count == total_count:
                    button_blocks = KeyboardMethods.single_button(
                        text=BotButton.TASK_ASSIGN,
                        callback_data=BotCallbackText.NULL
                    )
                else:
                    button_blocks = KeyboardMethods.single_button(
                        text=BotButton.ASSIGNING_TASK,
                        callback_data=BotCallbackText.NULL
                    )

                # 使用时间节流机制,只在指定时间间隔后才更新任务分配进度。
                current_time = asyncio.get_event_loop().time()
                # 已分配任务越多耗时越长,每满1百条将编辑间隔放大一档,降低长任务编辑消息的FloodWait风险。
                count_scale: int = max(1, (assigned_count + 99) // 100)
                if current_time - last_progress_update_time >= min(update_interval * count_scale, 600.0):
                    # 仅当已分配数较上次编辑时实际增长,才翻转沙漏图标,否则保持原图标。
                    sandglass = flip_emoji(
                        sandglass,
                        advanced=assigned_count > last_assigned_count,
                        emoji=Emoji.HOURGLASS
                    )
                    last_assigned_count = assigned_count
                    if await _progress(
                            _text=_(
                                '{text}\n🔎 Matched messages: {messages}, comments: {comments}, total: {total}.\n⭐️[{assigned}/{total}] Assigning download tasks.\n{sandglass}{progress}').format(
                                text=origin_callback_query_text,
                                messages=message_count,
                                comments=comment_count,
                                total=total_count,
                                assigned=assigned_count,
                                sandglass=sandglass,
                                progress=self.pb.bot(assigned_count, total_count)
                            ),
                            _entities=callback_query.message.entities,
                            _button_blocks=button_blocks
                    ) is not None:
                        last_progress_update_time = current_time
                await self.create_download_task(
                    message_ids=link,
                    single_link=True,
                    diy_download_type=diy_download_type,
                    owner=owner,
                    album_members=group_members_by_index.get(index),  # 媒体组传已筛选好的成员,整组打包。
                    album_chat_id=chat_id
                )
                assigned_count += 1
            # 后台跟踪已入队任务的真实完成度,持续刷新内联键盘进度条直至本轮全部结束:
            # 任务此时已全部入队,跟踪协程任何异常只记日志、绝不冒泡,不影响下载本身;
            # 命令协程不在此阻塞,进度消息由后台协程持有bot消息引用继续编辑。
            tracker: asyncio.Task = asyncio.create_task(
                self.track_download_chat_progress(
                    links=links,
                    bot_message=callback_query.message,
                    base_text=origin_callback_query_text,
                    message_count=message_count,
                    comment_count=comment_count,
                    matched_file_count=matched_file_count,
                    total_count=total_count
                ))
            self.chat_progress_trackers.add(tracker)
            tracker.add_done_callback(self.chat_progress_trackers.discard)
            return links
        except Exception as e:
            log.error(
                _('[Channel]:"{chat_id}", unable to download due to "{error}"').format(
                    chat_id=chat_id,
                    error=e
                ),
                exc_info=True
            )
            # 失败提示改为发送新消息,不覆盖原菜单,保留其"执行|取消任务"按钮以便重试或取消。
            asyncio.create_task(callback_query.message.reply_text(
                text=_(
                    '⚠️Unable to run the channel download task due to "{error}".\nRetry or cancel the task from the menu above.').format(
                    error=e
                )
            ))
