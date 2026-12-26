# coding=UTF-8
# Author:Gentlesprite
# Software:PyCharm
# File:download_chat.py
import datetime

from functools import partial

import pyrogram
from pyrogram.errors.exceptions.bad_request_400 import MessageNotModified

from trmd import (
    log,
    console
)
from trmd.language import _
from trmd.utils import (
    rich_text,
    attach_task,
    normalize_msgid,
    resolve_chat_id,
    format_limited_text,
    parse_task_callback,
    extract_message_text
)
from trmd.handlers.callback_context import CallbackContext
from trmd.handlers.callback_handler import CallbackHandler
from trmd.methods.keyboard.keyword_filter_button import KeywordFilterButton
from trmd.enums import (
    BotButton,
    DownloadType,
    KeywordFilter,
    BotCallbackText,
    BotCallbackPrefix,
    DateRangeFilter,
    CalenderKeyboard
)


class DownloadChatHandler(CallbackHandler):
    exact = (
        BotCallbackText.DOWNLOAD_CHAT_FILTER,
        BotCallbackText.DOWNLOAD_CHAT_DATE_FILTER,
        BotCallbackText.DOWNLOAD_CHAT_DTYPE_FILTER,
        BotCallbackText.DOWNLOAD_CHAT_KEYWORD_FILTER,
        BotCallbackText.DOWNLOAD_CHAT_TOPIC_FILTER,
        BotCallbackText.TOPIC_ENABLE_ALL,
        BotCallbackText.TOPIC_DISABLE_ALL,
        BotCallbackText.TOGGLE_DOWNLOAD_CHAT_DTYPE_VIDEO,
        BotCallbackText.TOGGLE_DOWNLOAD_CHAT_DTYPE_PHOTO,
        BotCallbackText.TOGGLE_DOWNLOAD_CHAT_DTYPE_AUDIO,
        BotCallbackText.TOGGLE_DOWNLOAD_CHAT_DTYPE_VOICE,
        BotCallbackText.TOGGLE_DOWNLOAD_CHAT_DTYPE_ANIMATION,
        BotCallbackText.TOGGLE_DOWNLOAD_CHAT_DTYPE_DOCUMENT,
        BotCallbackText.TOGGLE_DOWNLOAD_CHAT_DTYPE_VIDEO_NOTE,
        BotCallbackText.TOGGLE_DOWNLOAD_CHAT_DTYPE_LIVE_PHOTO,
        BotCallbackText.TOGGLE_DOWNLOAD_CHAT_COMMENT,
        BotCallbackText.TOGGLE_MATCH_FILE_NAME,
        BotCallbackText.TOGGLE_CASE_SENSITIVE,
        BotCallbackText.TOGGLE_MATCH_CAPTION,
        BotCallbackText.DOWNLOAD_CHAT_ID,
        BotCallbackText.DOWNLOAD_CHAT_ID_CANCEL,
        BotCallbackText.FILTER_START_DATE,
        BotCallbackText.FILTER_END_DATE,
        BotCallbackText.CONFIRM_KEYWORD,
        BotCallbackText.CANCEL_KEYWORD_INPUT
    )
    prefixes = (
        BotCallbackText.CANCEL_AND_RETURN,
        BotCallbackPrefix.TIME_INC,
        BotCallbackPrefix.TIME_DEC,
        BotCallbackPrefix.SET_TIME,
        BotCallbackPrefix.SET_SPECIFIC_TIME,
        BotCallbackPrefix.ADJUST_STEP,
        BotCallbackPrefix.SELECT_YEAR,
        BotCallbackPrefix.SET_YEAR,
        BotCallbackPrefix.SELECT_MONTH,
        BotCallbackPrefix.SET_MONTH,
        BotCallbackPrefix.DROP_KEYWORD,
        BotCallbackPrefix.IGNORE_KEYWORD,
        BotCallbackPrefix.TOGGLE_TOPIC,
        BotCallbackPrefix.TOPIC_PAGE,
        BotCallbackPrefix.TOPIC_RANGE
    )

    def match(self, data: str) -> bool:
        # 回调数据形如"{压缩后的回调数据}|{频道id}",先剥离任务身份再匹配。
        payload, _task = parse_task_callback(data)
        return (
                payload in self.exact
                or payload.startswith(self.prefixes)
                or payload == BotCallbackText.DOWNLOAD_CHAT_ID
        )

    async def handle(self, ctx: CallbackContext) -> None:
        downloader = ctx.downloader
        query = ctx.query
        kb = ctx.kb
        # 剥离挂载的任务身份:回调数据形如"{压缩后的回调数据}|{频道id}"。
        data, task = parse_task_callback(ctx.data)
        user_id = query.from_user.id
        # 回调数据必带任务身份,取不到的只可能是升级前的历史按钮,其任务已随重启清空,直接忽略。
        chat_id = resolve_chat_id(downloader.download_chat_filter, task)
        if chat_id is None or chat_id not in downloader.download_chat_filter:
            return None
        has_topic: bool = bool(downloader.download_chat_filter[chat_id].get('topic'))
        if data in (BotCallbackText.DOWNLOAD_CHAT_ID, BotCallbackText.DOWNLOAD_CHAT_ID_CANCEL):
            downloader.adding_keywords.pop(chat_id, None)
            downloader.add_keyword_mode_handler(
                chat_id=user_id,
                task_chat_id=chat_id,
                callback_query=query,
                callback_prompt=partial(self.__filter_prompt, downloader, chat_id),
                enable=False
            )
            if data == BotCallbackText.DOWNLOAD_CHAT_ID:
                # 点击执行任务时统一打印记录download_chat配置的字典,无论是否使用关键词,便于核对本次任务的筛选条件。
                log.info(_('Executing /download_chat task, current filter config: "{filter}".').format(
                    filter=downloader.download_chat_filter
                ))
                # 仅任务结束(返回列表,含零匹配的空列表)才清除配置;运行时异常保留配置与原菜单,便于直接重试。
                if await downloader.download_chat(chat_id=chat_id, callback_query=query) is not None:
                    self.__remove_chat_id(downloader, chat_id)
                    # 仅当指针指向本次结束的任务时才清理,避免误清同一用户的其它任务。
                    if downloader.download_chat_active.get(user_id) == chat_id:
                        downloader.download_chat_active.pop(user_id, None)
            elif data == BotCallbackText.DOWNLOAD_CHAT_ID_CANCEL:
                self.__remove_chat_id(downloader, chat_id)
                # 仅当指针指向本次结束的任务时才清理,避免误清同一用户的其它任务。
                if downloader.download_chat_active.get(user_id) == chat_id:
                    downloader.download_chat_active.pop(user_id, None)
                await query.message.edit_text(
                    rich_message=pyrogram.types.InputRichMessage(
                        blocks=[
                            pyrogram.types.InputRichBlockParagraph(
                                text=rich_text(extract_message_text(query.message))
                            ),
                            *kb.single_button(
                                text=BotButton.TASK_CANCEL,
                                callback_data=BotCallbackText.NULL
                            )
                        ],
                        skip_entity_detection=True
                    )
                )
        elif data.startswith(BotCallbackText.CANCEL_AND_RETURN):
            # 取消并返回:把当前编辑端恢复到进入日历时的快照值,另一端不动。
            dtype = data.rsplit('_', 1)[-1]
            date_type = f'{dtype}_date'
            snapshot_field = f'{date_type}_snapshot'
            date_range: DateRangeFilter = downloader.download_chat_filter[chat_id]['date_range']
            setattr(date_range, date_type, getattr(date_range, snapshot_field))
            setattr(date_range, snapshot_field, None)
            try:
                await query.message.edit_text(
                    rich_message=pyrogram.types.InputRichMessage(
                        blocks=[
                            pyrogram.types.InputRichBlockParagraph(
                                text=rich_text(self.__filter_prompt(downloader, chat_id))
                            ),
                            *attach_task(kb.filter_date_range_button(), chat_id)
                        ],
                        skip_entity_detection=True
                    )
                )
            except MessageNotModified:
                pass
        elif data in (BotCallbackText.DOWNLOAD_CHAT_FILTER, BotCallbackText.DOWNLOAD_CHAT_DATE_FILTER):
            if data == BotCallbackText.DOWNLOAD_CHAT_DATE_FILTER:
                start_time, end_time = self.__get_update_time(downloader, chat_id)
                if not await self.__verification_time(query, start_time, end_time):
                    return None
                # 确认日期后清除两端快照,取消操作不再可回退。
                date_range: DateRangeFilter = downloader.download_chat_filter[chat_id]['date_range']
                date_range.start_date_snapshot = None
                date_range.end_date_snapshot = None
            try:
                await query.message.edit_text(
                    rich_message=pyrogram.types.InputRichMessage(
                        blocks=[
                            pyrogram.types.InputRichBlockParagraph(
                                text=rich_text(self.__filter_prompt(downloader, chat_id))
                            ),
                            *attach_task(
                                kb.download_chat_filter_button(
                                    downloader.download_chat_filter[chat_id]['comment'], has_topic
                                ) if data == BotCallbackText.DOWNLOAD_CHAT_FILTER else kb.filter_date_range_button(),
                                chat_id
                            )
                        ],
                        skip_entity_detection=True
                    )
                )
            except MessageNotModified:
                pass  # 菜单内容未变化(如重复设置同一日期),属良性no-op。
        elif data in (BotCallbackText.FILTER_START_DATE, BotCallbackText.FILTER_END_DATE):
            dtype = None
            date_type = ''
            p_s_d = ''
            if data == BotCallbackText.FILTER_START_DATE:
                dtype = CalenderKeyboard.START_TIME_BUTTON
                date_type = 'start_date'
                p_s_d = _('Start')
            elif data == BotCallbackText.FILTER_END_DATE:
                dtype = CalenderKeyboard.END_TIME_BUTTON
                date_type = 'end_date'
                p_s_d = _('End')
            # 进入日历时快照当前端的值,供"取消并返回"恢复;另一端不动。
            date_range: DateRangeFilter = downloader.download_chat_filter[chat_id]['date_range']
            setattr(date_range, f'{date_type}_snapshot', getattr(date_range, date_type))
            # 已选过日期时,日历直接跳到选中日期所在的年月,并绿色标记那一天。
            start_time, end_time = self.__get_update_time(downloader, chat_id)
            selected_time = start_time if data == BotCallbackText.FILTER_START_DATE else end_time
            selected_date = None
            year = datetime.datetime.now().year
            month = datetime.datetime.now().month
            if isinstance(selected_time, datetime.datetime):
                selected_date = selected_time.strftime('%Y-%m-%d %H:%M:%S')
                year = selected_time.year
                month = selected_time.month
            await kb.calendar_keyboard(
                dtype=dtype,
                year=year,
                month=month,
                selected_date=selected_date,
                chat_id=chat_id,
                text=_('📅Select {p_s_d} date:\n{filter_prompt}').format(
                    p_s_d=p_s_d,
                    filter_prompt=self.__filter_prompt(downloader, chat_id)
                )
            )
        elif data.startswith('adjust_step_'):
            parts = data.split('_')
            dtype = parts[-2]
            current_step = int(parts[-1])
            step_sequence = [1, 2, 5, 10, 15, 20]
            current_index = step_sequence.index(current_step)
            next_index = (current_index + 1) % len(step_sequence)
            new_step = step_sequence[next_index]
            date_range: DateRangeFilter = downloader.download_chat_filter[chat_id]['date_range']
            date_range.adjust_step = new_step
            current_date = datetime.datetime.fromtimestamp(
                getattr(date_range, f'{dtype}_date')
            ).strftime('%Y-%m-%d %H:%M:%S')
            await query.message.edit_text(
                rich_message=pyrogram.types.InputRichMessage(
                    blocks=[
                        pyrogram.types.InputRichBlockParagraph(
                            text=rich_text(extract_message_text(query.message))
                        ),
                        *attach_task(
                            kb.time_keyboard(
                                dtype=dtype,
                                date=current_date,
                                adjust_step=new_step
                            ),
                            chat_id
                        )
                    ],
                    skip_entity_detection=True
                )
            )
        elif data.startswith(('time_inc_', 'time_dec_')):
            parts = data.split('_')
            dtype = None
            if 'start' in data:
                dtype = CalenderKeyboard.START_TIME_BUTTON
            elif 'end' in data:
                dtype = CalenderKeyboard.END_TIME_BUTTON
            if 'month' in data:
                year = int(parts[-2])
                month = int(parts[-1])
                start_time, end_time = self.__get_update_time(downloader, chat_id)
                selected_time = start_time if dtype == CalenderKeyboard.START_TIME_BUTTON else end_time
                selected_date = selected_time.strftime('%Y-%m-%d %H:%M:%S') if isinstance(
                    selected_time,
                    datetime.datetime
                ) else None
                await kb.calendar_keyboard(year=year, month=month, dtype=dtype, selected_date=selected_date,
                                           chat_id=chat_id)
                log.info(_('Date switched to {year} year, {month} month.').format(year=year, month=month))
        elif data.startswith(BotCallbackPrefix.SELECT_YEAR):
            # 打开年份选择键盘,回调数据形如"select_year_{start|end}_{页面中心年}_{当前月}_{选中年份}"。
            parts = data.split('_')
            dtype = None
            if 'start' in data:
                dtype = CalenderKeyboard.START_TIME_BUTTON
            elif 'end' in data:
                dtype = CalenderKeyboard.END_TIME_BUTTON
            try:
                year = int(parts[-3])
                month = int(parts[-2])
                selected_year = int(parts[-1])
            except ValueError:
                # 兼容缺少选中年份参数的旧回调数据,此时选中年份即页面中心年。
                year = int(parts[-2])
                month = int(parts[-1])
                selected_year = year
            await kb.year_keyboard(dtype=dtype, year=year, month=month, selected_year=selected_year, chat_id=chat_id)
            log.info(_('Opened year selection, selected year: {year}, selected month: {month} month.').format(
                year=selected_year,
                month=month
            ))
        elif data.startswith(BotCallbackPrefix.SET_YEAR):
            # 选定年份后回到日历视图,回调数据形如"set_year_{start|end}_{所选年}_{当前月}"。
            parts = data.split('_')
            dtype = None
            if 'start' in data:
                dtype = CalenderKeyboard.START_TIME_BUTTON
            elif 'end' in data:
                dtype = CalenderKeyboard.END_TIME_BUTTON
            year = int(parts[-2])
            month = int(parts[-1])
            start_time, end_time = self.__get_update_time(downloader, chat_id)
            selected_time = start_time if dtype == CalenderKeyboard.START_TIME_BUTTON else end_time
            selected_date = selected_time.strftime('%Y-%m-%d %H:%M:%S') if isinstance(
                selected_time,
                datetime.datetime
            ) else None
            await kb.calendar_keyboard(
                year=year,
                month=month,
                dtype=dtype,
                selected_date=selected_date,
                chat_id=chat_id
            )
            log.info(_('Date switched to {year} year, {month} month.').format(year=year, month=month))
        elif data.startswith(BotCallbackPrefix.SELECT_MONTH):
            # 点击年份后打开月份选择,回调数据形如"select_month_{start|end}_{所选年}_{当前月}"。
            parts = data.split('_')
            dtype = None
            if 'start' in data:
                dtype = CalenderKeyboard.START_TIME_BUTTON
            elif 'end' in data:
                dtype = CalenderKeyboard.END_TIME_BUTTON
            year = int(parts[-2])
            month = int(parts[-1])
            await kb.month_keyboard(dtype=dtype, year=year, month=month, chat_id=chat_id)
            log.info(
                _('Opened month selection, selected year: {year}, selected month: {month} month.').format(
                    year=year,
                    month=month
                )
            )
        elif data.startswith(BotCallbackPrefix.SET_MONTH):
            # 选定月份后回到日历,回调数据形如set_month_{start|end}_{所选年}_{所选月}。
            parts = data.split('_')
            dtype = None
            if 'start' in data:
                dtype = CalenderKeyboard.START_TIME_BUTTON
            elif 'end' in data:
                dtype = CalenderKeyboard.END_TIME_BUTTON
            year = int(parts[-2])
            month = int(parts[-1])
            start_time, end_time = self.__get_update_time(downloader, chat_id)
            selected_time = start_time if dtype == CalenderKeyboard.START_TIME_BUTTON else end_time
            selected_date = selected_time.strftime('%Y-%m-%d %H:%M:%S') if isinstance(
                selected_time,
                datetime.datetime
            ) else None
            await kb.calendar_keyboard(
                year=year,
                month=month,
                dtype=dtype,
                selected_date=selected_date,
                chat_id=chat_id
            )
            log.info(_('Date switched to {year} year, {month} month.').format(year=year, month=month))
        elif data.startswith(('set_time_', 'set_specific_time_')):
            parts = data.split('_')
            date = parts[-1]
            dtype = parts[-2]
            date_type = ''
            p_s_d = ''
            timestamp = datetime.datetime.timestamp(datetime.datetime.strptime(date, '%Y-%m-%d %H:%M:%S'))
            if 'start' in data:
                date_type = 'start_date'
                p_s_d = _('Start')
            elif 'end' in data:
                date_type = 'end_date'
                p_s_d = _('End')
            setattr(downloader.download_chat_filter[chat_id]['date_range'], date_type, timestamp)
            try:
                await query.message.edit_text(
                    rich_message=pyrogram.types.InputRichMessage(
                        blocks=[
                            pyrogram.types.InputRichBlockParagraph(text=rich_text(_(
                                '📅Select {p_s_d} date:\n{filter_prompt}'
                            ).format(
                                p_s_d=p_s_d,
                                filter_prompt=self.__filter_prompt(downloader, chat_id)
                            ))),
                            *attach_task(
                                kb.time_keyboard(
                                    dtype=dtype,
                                    date=date,
                                    adjust_step=downloader.download_chat_filter[chat_id]['date_range'].adjust_step
                                ),
                                chat_id
                            )
                        ],
                        skip_entity_detection=True
                    )
                )
            except MessageNotModified:
                pass
            start_time, end_time = self.__get_update_time(downloader, chat_id)
            date_range: DateRangeFilter = downloader.download_chat_filter[chat_id]['date_range']
            log.info(
                _('Date setting, start date: {start}, end date: {end}, DateRangeFilter instance: "{date_range}".').format(
                    start=start_time,
                    end=end_time,
                    date_range=date_range
                ))
        elif data.startswith(('drop_keyword_', 'ignore_keyword')):
            if data.startswith('drop_keyword_'):
                # 回调数据只携带关键词在列表中的下标,避免超长关键词把callback_data撑破64字节限制。
                keyword_list: list = downloader.adding_keywords.get(chat_id, [])
                try:
                    keyword_index: int = int(data.split('_')[-1])
                except ValueError:  # 历史按钮携带的是关键词原文而非下标,直接忽略。
                    keyword_index = -1
                if 0 <= keyword_index < len(keyword_list):
                    keyword = keyword_list[keyword_index]
                    downloader.download_chat_filter.get(chat_id, {}).get('keyword', KeywordFilter()).keyword.pop(
                        keyword, None)
                    keyword_list.remove(keyword)
            try:
                await query.message.edit_text(
                    rich_message=pyrogram.types.InputRichMessage(
                        blocks=[
                            pyrogram.types.InputRichBlockParagraph(
                                text=rich_text(self.__filter_prompt(downloader, chat_id))
                            ),
                            *attach_task(
                                KeywordFilterButton.keyword_filter_button(
                                    downloader.adding_keywords.get(chat_id, []),
                                    match_caption=downloader.download_chat_filter[chat_id]['keyword'].match_caption,
                                    match_file_name=downloader.download_chat_filter[chat_id]['keyword'].match_file_name,
                                    case_sensitive=downloader.download_chat_filter[chat_id]['keyword'].case_sensitive
                                ),
                                chat_id
                            )
                        ],
                        skip_entity_detection=True
                    )
                )
            except MessageNotModified:
                pass
        elif data in (
                BotCallbackText.DOWNLOAD_CHAT_DTYPE_FILTER,
                BotCallbackText.TOGGLE_DOWNLOAD_CHAT_DTYPE_VIDEO,
                BotCallbackText.TOGGLE_DOWNLOAD_CHAT_DTYPE_PHOTO,
                BotCallbackText.TOGGLE_DOWNLOAD_CHAT_DTYPE_AUDIO,
                BotCallbackText.TOGGLE_DOWNLOAD_CHAT_DTYPE_VOICE,
                BotCallbackText.TOGGLE_DOWNLOAD_CHAT_DTYPE_ANIMATION,
                BotCallbackText.TOGGLE_DOWNLOAD_CHAT_DTYPE_DOCUMENT,
                BotCallbackText.TOGGLE_DOWNLOAD_CHAT_DTYPE_VIDEO_NOTE,
                BotCallbackText.TOGGLE_DOWNLOAD_CHAT_DTYPE_LIVE_PHOTO
        ):
            try:
                if data == BotCallbackText.TOGGLE_DOWNLOAD_CHAT_DTYPE_VIDEO:
                    self.__toggle_download_chat_dtype(downloader, chat_id, 'video')
                elif data == BotCallbackText.TOGGLE_DOWNLOAD_CHAT_DTYPE_PHOTO:
                    self.__toggle_download_chat_dtype(downloader, chat_id, 'photo')
                elif data == BotCallbackText.TOGGLE_DOWNLOAD_CHAT_DTYPE_AUDIO:
                    self.__toggle_download_chat_dtype(downloader, chat_id, 'audio')
                elif data == BotCallbackText.TOGGLE_DOWNLOAD_CHAT_DTYPE_VOICE:
                    self.__toggle_download_chat_dtype(downloader, chat_id, 'voice')
                elif data == BotCallbackText.TOGGLE_DOWNLOAD_CHAT_DTYPE_ANIMATION:
                    self.__toggle_download_chat_dtype(downloader, chat_id, 'animation')
                elif data == BotCallbackText.TOGGLE_DOWNLOAD_CHAT_DTYPE_DOCUMENT:
                    self.__toggle_download_chat_dtype(downloader, chat_id, 'document')
                elif data == BotCallbackText.TOGGLE_DOWNLOAD_CHAT_DTYPE_VIDEO_NOTE:
                    self.__toggle_download_chat_dtype(downloader, chat_id, 'video_note')
                elif data == BotCallbackText.TOGGLE_DOWNLOAD_CHAT_DTYPE_LIVE_PHOTO:
                    self.__toggle_download_chat_dtype(downloader, chat_id, 'live_photo')
                await query.message.edit_text(
                    rich_message=pyrogram.types.InputRichMessage(
                        blocks=[
                            pyrogram.types.InputRichBlockParagraph(
                                text=rich_text(self.__filter_prompt(downloader, chat_id))
                            ),
                            *attach_task(
                                kb.toggle_download_chat_type_filter_button(
                                    downloader.download_chat_filter[chat_id]
                                ),
                                chat_id
                            )
                        ],
                        skip_entity_detection=True
                    )
                )
            except MessageNotModified:
                pass
            except ValueError:
                await query.message.reply_text(_('⚠️Select at least one download type'))
            except Exception as e:
                await query.message.reply_text(_('Download type settings failed.\n(See the terminal for details)'))
                log.error(_('Download type settings failed due to "{error}"').format(
                    error=e
                ), exc_info=True)
        elif data in (
                BotCallbackText.DOWNLOAD_CHAT_KEYWORD_FILTER,
                BotCallbackText.CONFIRM_KEYWORD,
                BotCallbackText.CANCEL_KEYWORD_INPUT
        ):
            if data == BotCallbackText.DOWNLOAD_CHAT_KEYWORD_FILTER:
                # 同一用户同时只保留一个输入模式,从其它任务切换过来时提示归属,避免关键词被误写到上一个任务。
                previous = downloader.keyword_handlers.get(user_id)
                switched: bool = previous is not None and previous[0] != chat_id
                panel_text: str = self.__filter_prompt(downloader, chat_id)
                if switched:
                    panel_text = _(
                        '{panel_text}\n⚠️Keyword input has switched to this task, subsequent input will be written to this task.').format(
                        panel_text=panel_text
                    )
                try:
                    await query.message.edit_text(
                        rich_message=pyrogram.types.InputRichMessage(
                            blocks=[
                                pyrogram.types.InputRichBlockParagraph(
                                    text=rich_text(panel_text)
                                ),
                                *attach_task(
                                    kb.keyword_filter_button(
                                        downloader.adding_keywords.get(chat_id, []),
                                        match_caption=downloader.download_chat_filter[chat_id][
                                            'keyword'].match_caption,
                                        match_file_name=downloader.download_chat_filter[chat_id][
                                            'keyword'].match_file_name,
                                        case_sensitive=downloader.download_chat_filter[chat_id][
                                            'keyword'].case_sensitive
                                    ),
                                    chat_id
                                )
                            ],
                            skip_entity_detection=True
                        )
                    )
                except MessageNotModified:
                    pass
                downloader.add_keyword_mode_handler(
                    enable=True,
                    chat_id=user_id,
                    task_chat_id=chat_id,
                    callback_query=query,
                    callback_prompt=partial(self.__filter_prompt, downloader, chat_id)
                )
            elif data == BotCallbackText.CONFIRM_KEYWORD:
                downloader.add_keyword_mode_handler(
                    enable=False,
                    chat_id=user_id,
                    task_chat_id=chat_id,
                    callback_query=query,
                    callback_prompt=partial(self.__filter_prompt, downloader, chat_id)
                )
                try:
                    await query.message.edit_text(
                        rich_message=pyrogram.types.InputRichMessage(
                            blocks=[
                                pyrogram.types.InputRichBlockParagraph(
                                    text=rich_text(self.__filter_prompt(downloader, chat_id))
                                ),
                                *attach_task(
                                    kb.download_chat_filter_button(
                                        include_comment=downloader.download_chat_filter[chat_id]['comment'],
                                        has_topic=has_topic
                                    ),
                                    chat_id
                                )
                            ],
                            skip_entity_detection=True
                        )
                    )
                except MessageNotModified:
                    pass
            elif data == BotCallbackText.CANCEL_KEYWORD_INPUT:
                downloader.adding_keywords.pop(chat_id, None)
                downloader.add_keyword_mode_handler(
                    enable=False,
                    chat_id=user_id,
                    task_chat_id=chat_id,
                    callback_query=query,
                    callback_prompt=partial(self.__filter_prompt, downloader, chat_id)
                )
                downloader.download_chat_filter[chat_id]['keyword'].keyword.clear()
                try:
                    await query.message.edit_text(
                        rich_message=pyrogram.types.InputRichMessage(
                            blocks=[
                                pyrogram.types.InputRichBlockParagraph(
                                    text=rich_text(self.__filter_prompt(downloader, chat_id))
                                ),
                                *attach_task(
                                    kb.download_chat_filter_button(
                                        include_comment=downloader.download_chat_filter[chat_id]['comment'],
                                        has_topic=has_topic
                                    ),
                                    chat_id
                                )
                            ],
                            skip_entity_detection=True
                        )
                    )
                except MessageNotModified:
                    pass
        elif data == BotCallbackText.TOGGLE_MATCH_FILE_NAME:
            keyword_config = downloader.download_chat_filter[chat_id]['keyword']
            status = keyword_config.match_file_name
            # 标题与文件名至少保留一个参与匹配,否则关键词无法命中任何内容。
            if status and not keyword_config.match_caption:
                await query.message.reply_text(
                    _('⚠️Select at least one keyword matching condition (caption or file name)'))
                return None
            keyword_config.match_file_name = not status
            try:
                await query.message.edit_text(
                    rich_message=pyrogram.types.InputRichMessage(
                        blocks=[
                            pyrogram.types.InputRichBlockParagraph(
                                text=rich_text(self.__filter_prompt(downloader, chat_id))
                            ),
                            *attach_task(
                                kb.keyword_filter_button(
                                    downloader.adding_keywords.get(chat_id, []),
                                    match_caption=downloader.download_chat_filter[chat_id]['keyword'].match_caption,
                                    match_file_name=downloader.download_chat_filter[chat_id]['keyword'].match_file_name,
                                    case_sensitive=downloader.download_chat_filter[chat_id]['keyword'].case_sensitive
                                ),
                                chat_id
                            )
                        ],
                        skip_entity_detection=True
                    )
                )
            except MessageNotModified:
                pass
        elif data == BotCallbackText.TOGGLE_CASE_SENSITIVE:
            status = downloader.download_chat_filter[chat_id]['keyword'].case_sensitive
            downloader.download_chat_filter[chat_id]['keyword'].case_sensitive = not status
            try:
                await query.message.edit_text(
                    rich_message=pyrogram.types.InputRichMessage(
                        blocks=[
                            pyrogram.types.InputRichBlockParagraph(
                                text=rich_text(self.__filter_prompt(downloader, chat_id))
                            ),
                            *attach_task(
                                kb.keyword_filter_button(
                                    downloader.adding_keywords.get(chat_id, []),
                                    match_caption=downloader.download_chat_filter[chat_id]['keyword'].match_caption,
                                    match_file_name=downloader.download_chat_filter[chat_id]['keyword'].match_file_name,
                                    case_sensitive=downloader.download_chat_filter[chat_id]['keyword'].case_sensitive
                                ),
                                chat_id
                            )
                        ],
                        skip_entity_detection=True
                    )
                )
            except MessageNotModified:
                pass
        elif data == BotCallbackText.TOGGLE_MATCH_CAPTION:
            keyword_config = downloader.download_chat_filter[chat_id]['keyword']
            status = keyword_config.match_caption
            # 标题与文件名至少保留一个参与匹配,否则关键词无法命中任何内容。
            if status and not keyword_config.match_file_name:
                await query.message.reply_text(
                    _('⚠️Select at least one keyword matching condition (caption or file name)'))
                return None
            keyword_config.match_caption = not status
            try:
                await query.message.edit_text(
                    rich_message=pyrogram.types.InputRichMessage(
                        blocks=[
                            pyrogram.types.InputRichBlockParagraph(
                                text=rich_text(self.__filter_prompt(downloader, chat_id))
                            ),
                            *attach_task(
                                kb.keyword_filter_button(
                                    downloader.adding_keywords.get(chat_id, []),
                                    match_caption=downloader.download_chat_filter[chat_id]['keyword'].match_caption,
                                    match_file_name=downloader.download_chat_filter[chat_id]['keyword'].match_file_name,
                                    case_sensitive=downloader.download_chat_filter[chat_id]['keyword'].case_sensitive
                                ),
                                chat_id
                            )
                        ],
                        skip_entity_detection=True
                    )
                )
            except MessageNotModified:
                pass
        elif data == BotCallbackText.TOGGLE_DOWNLOAD_CHAT_COMMENT:
            status = downloader.download_chat_filter[chat_id]['comment']
            downloader.download_chat_filter[chat_id]['comment'] = not status
            try:
                await query.message.edit_text(
                    rich_message=pyrogram.types.InputRichMessage(
                        blocks=[
                            pyrogram.types.InputRichBlockParagraph(
                                text=rich_text(self.__filter_prompt(downloader, chat_id))
                            ),
                            *attach_task(
                                kb.download_chat_filter_button(
                                    downloader.download_chat_filter[chat_id]['comment'], has_topic
                                ),
                                chat_id
                            )
                        ],
                        skip_entity_detection=True
                    )
                )
            except MessageNotModified:
                pass
        elif (data == BotCallbackText.DOWNLOAD_CHAT_TOPIC_FILTER
              or data in (BotCallbackText.TOPIC_ENABLE_ALL, BotCallbackText.TOPIC_DISABLE_ALL)
              or data.startswith(BotCallbackPrefix.TOGGLE_TOPIC)
              or data.startswith(BotCallbackPrefix.TOPIC_PAGE)
              or data.startswith(BotCallbackPrefix.TOPIC_RANGE)):
            topic: dict = downloader.download_chat_filter[chat_id]['topic']
            if not topic:
                return None
            # 页码随任务配置存放:任务结束/取消时__remove_chat_id整体释放,按chat_id天然隔离多任务并发。
            filter_config: dict = downloader.download_chat_filter[chat_id]
            page: int = filter_config.get('topic_page', 1)
            if data.startswith(BotCallbackPrefix.TOPIC_PAGE):
                # 历史按钮或被截断的回调数据可能带非法页码,解析失败回退首页,避免整条命令报错。
                try:
                    page = int(data[len(BotCallbackPrefix.TOPIC_PAGE):])
                except ValueError:
                    page = 1
            if data in (BotCallbackText.TOPIC_ENABLE_ALL, BotCallbackText.TOPIC_DISABLE_ALL):
                # 批量开关作用于全部话题(跨页),全部打开即全部置True;
                # 全部关闭保留一个开启:优先id=1,
                # 无id=1时取按id升序第一个(这种情况理论不可达,因此后续的"全部关闭(但保留id为1的话题)"按钮中的括弧提示直接硬编码即可),
                # 保证excluded_topics不会覆盖全部话题,避免检索不到任何消息。
                if data == BotCallbackText.TOPIC_ENABLE_ALL:
                    for topic_key in topic:
                        topic[topic_key] = True
                else:
                    topic_keys_sorted = sorted(topic, key=lambda _key: int(_key.split('(')[0]))
                    keep_key = next(
                        (_key for _key in topic_keys_sorted if _key.split('(')[0] == '1'),
                        topic_keys_sorted[0]
                    )
                    for topic_key in topic:
                        topic[topic_key] = (topic_key == keep_key)
            elif data.startswith(BotCallbackPrefix.TOGGLE_TOPIC):
                topic_id = data[len(BotCallbackPrefix.TOGGLE_TOPIC):]
                topic_key = next((key for key in topic if key.split('(')[0] == topic_id), None)
                if topic_key:
                    # 至少保留一个开启的话题,否则没有消息可下载。
                    if topic[topic_key] and list(topic.values()).count(True) == 1:
                        await query.message.reply_text(_('⚠️Select at least one topic'))
                        return None
                    topic[topic_key] = not topic[topic_key]
            # 页码收敛与总页数统一由topic_filter_button给出,面板不再另算一套分页常量。
            topic_markup, page, total_pages = kb.topic_filter_button(topic, page)
            filter_config['topic_page'] = page
            if data.startswith(BotCallbackPrefix.TOPIC_RANGE):
                # 区间范围只由回调数据携带,不写入配置;非法/被截断的数据回退到全部页码。
                try:
                    parts = data[len(BotCallbackPrefix.TOPIC_RANGE):].split('_')
                    start, end = int(parts[0]), int(parts[1])
                except (ValueError, IndexError):
                    start, end = 1, total_pages
                markup = kb.topic_page_menu_button(total_pages, page, start, end)
                text = _('📄Select page (total {total_pages} pages, current page {page})').format(
                    total_pages=total_pages,
                    page=page
                )
            else:
                markup = topic_markup
                text = self.__filter_prompt(downloader, chat_id)
            try:
                await query.message.edit_text(
                    rich_message=pyrogram.types.InputRichMessage(
                        blocks=[
                            pyrogram.types.InputRichBlockParagraph(text=rich_text(text)),
                            *attach_task(markup, chat_id)
                        ],
                        skip_entity_detection=True
                    )
                )
            except MessageNotModified:
                pass

    @staticmethod
    def __get_update_time(downloader, chat_id):
        date_range: DateRangeFilter = downloader.download_chat_filter[chat_id]['date_range']
        start_timestamp = date_range.start_date
        end_timestamp = date_range.end_date
        start_time = datetime.datetime.fromtimestamp(start_timestamp) if start_timestamp else _('Earliest')
        end_time = datetime.datetime.fromtimestamp(end_timestamp) if end_timestamp else _('Latest')
        return start_time, end_time

    @staticmethod
    def __get_format_dtype(downloader, chat_id):
        dtype_filter = downloader.download_chat_filter[chat_id]['download_type']
        download_type = [dtype for dtype in DownloadType() if getattr(dtype_filter, dtype)]
        return ','.join([_(normalize_msgid(str(i))) for i in download_type])

    @staticmethod
    def __get_format_keywords(downloader, chat_id):
        keywords = downloader.download_chat_filter[chat_id]['keyword'].keyword
        if not keywords:
            return _('Not set')
        return format_limited_text(keywords.keys(), unit=_('keyword(s)'))

    @staticmethod
    def __get_format_comment_status(downloader, chat_id):
        status = downloader.download_chat_filter[chat_id]['comment']
        return _('On') if status else _('Off')

    @staticmethod
    def __remove_chat_id(downloader, chat_id):
        if chat_id in downloader.download_chat_filter:
            downloader.download_chat_filter.pop(chat_id)
            log.info(_('"{chat_id}" removed from "{filter}".').format(
                chat_id=chat_id,
                filter=downloader.download_chat_filter
            ))

    def __filter_prompt(self, downloader, chat_id):
        start_time, end_time = self.__get_update_time(downloader, chat_id)
        topic: dict = downloader.download_chat_filter[chat_id].get('topic', {})
        topic_prompt: str = format_limited_text(
            sorted((topic_key.split('(')[0] for topic_key, status in topic.items() if status), key=int)
            if topic else [], unit=_('topic(s)')
        )
        topic_line: str = _('\n🗂️Included topics: {topic_prompt}').format(
            topic_prompt=topic_prompt
        ) if topic_prompt else ''
        keyword_config = downloader.download_chat_filter[chat_id]['keyword']
        scope_line = ''
        if keyword_config.keyword:
            scope = ','.join([
                _('Caption included in matching') if keyword_config.match_caption else _(
                    'Caption not included in matching'),
                _('File name included in matching') if keyword_config.match_file_name else _(
                    'File name not included in matching'),
                _('Case sensitive') if keyword_config.case_sensitive else _('Case insensitive')
            ])
            scope_line = _('\n🔐Current keyword matching conditions: {scope}').format(scope=scope)
        return (
            _('💬Download channel:`{chat_id}`\n⏮️Current start date:{start_time}\n⏭️Current end date:{end_time}\n📝Current download types:{dtype}\n🔑Current matching keyword:{keyword}{scope_line}\n👥Include comments:{comment_status}{topic_line}').format(
                chat_id=chat_id,
                start_time=start_time,
                end_time=end_time,
                dtype=self.__get_format_dtype(downloader, chat_id),
                keyword=self.__get_format_keywords(downloader, chat_id),
                scope_line=scope_line,
                comment_status=self.__get_format_comment_status(downloader, chat_id),
                topic_line=topic_line
            )
        )

    @staticmethod
    async def __verification_time(query, start_time, end_time) -> bool:
        if isinstance(start_time, datetime.datetime) and isinstance(end_time, datetime.datetime):
            if start_time > end_time:
                await query.message.reply_text(
                    text=_('❌Date setting failed\n`start date ({start_time})` > '
                           '`end date ({end_time})`\n').format(
                        start_time=start_time, end_time=end_time)
                )
                return False
            elif start_time == end_time:
                await query.message.reply_text(
                    text=_('❌Date setting failed\n`start date ({start_time})` = '
                           '`end date ({end_time})`\n').format(
                        start_time=start_time, end_time=end_time)
                )
                return False
        return True

    @staticmethod
    def __toggle_download_chat_dtype(downloader, chat_id, param):
        dtype_filter = downloader.download_chat_filter[chat_id]['download_type']
        status = getattr(dtype_filter, param)
        if sum(1 for dtype in DownloadType() if getattr(dtype_filter, dtype)) == 1 and status:
            raise ValueError
        setattr(dtype_filter, param, not status)
        f_s = _('Disable') if status else _('Enable')
        f_p = _('Set "{param}" type {status} for the /download_chat command.').format(status=f_s, param=param)
        log.info(_('{prefix}Current /download_chat download type settings: "{dtype}".').format(prefix=f_p,
                                                                                               dtype=dtype_filter))
