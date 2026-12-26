# coding=UTF-8
# Author:Gentlesprite
# Software:PyCharm
# File:topic_page_menu_button.py
import pyrogram

from trmd.enums import (
    BotButton,
    BotCallbackText,
    BotCallbackPrefix
)


class TopicPageMenuButton:
    @staticmethod
    def topic_page_menu_button(
            total_pages: int,
            page: int = 1,
            start: int = 1,
            end: int = 0,
            per_row: int = 4,
            max_buttons: int = 20
    ):
        """生成页码选择面板:区间过宽时递归细分为子区间,区间内页数不多时列成可直达的页码按钮。

        end<=0表示展开到最后一页;区间范围由回调数据携带,不写入任务配置,避免残留状态。
        """
        total_pages = max(1, total_pages)
        # page收敛:None/0/负数回退到1,越界回退到total_pages,与start/end一致防御非法回调。
        page = max(1, min(page or 1, total_pages))
        end = total_pages if end <= 0 else min(end, total_pages)
        start = max(1, min(start, total_pages))
        end = max(start, end)
        span = end - start + 1
        keyboard = []
        if span <= max_buttons:
            for row_start in range(start, end + 1, per_row):
                keyboard.append(pyrogram.types.InputRichBlockButtons(buttons=[
                    pyrogram.types.RichMessageButton(
                        text=str(n),
                        callback_data=f'{BotCallbackPrefix.TOPIC_PAGE}{n}',
                        # 当前所在页用绿色按钮标记,与日期/年份面板的选中态风格一致。
                        style=(pyrogram.enums.ButtonStyle.SUCCESS if n == page
                               else pyrogram.enums.ButtonStyle.DEFAULT)
                    )
                    for n in range(row_start, min(row_start + per_row, end + 1))
                ]))
        else:
            width = max(1, (span + max_buttons - 1) // max_buttons)
            ranges = []
            cursor = start
            while cursor <= end:
                range_end = min(cursor + width - 1, end)
                ranges.append((cursor, range_end))
                cursor = range_end + 1
            for index in range(0, len(ranges), per_row):
                keyboard.append(pyrogram.types.InputRichBlockButtons(buttons=[
                    pyrogram.types.RichMessageButton(
                        text=f'{range_start}~{range_end}',
                        callback_data=f'{BotCallbackPrefix.TOPIC_RANGE}{range_start}_{range_end}',
                        # 当前页落在某区间时,该区间也标记绿色,与页码层选中态呼应,指明下钻路径。
                        style=(pyrogram.enums.ButtonStyle.SUCCESS if range_start <= page <= range_end
                               else pyrogram.enums.ButtonStyle.DEFAULT)
                    )
                    for range_start, range_end in ranges[index:index + per_row]
                ]))
        # 已在顶层时不再显示「返回顶层」:否则点击等于重绘自己,只会抛MessageNotModified,用户看到毫无反应。
        footer = []
        if start > 1 or end < total_pages:
            footer.append(
                pyrogram.types.RichMessageButton(
                    text=BotButton.TOPIC_BACK_TO_TOP,
                    callback_data=f'{BotCallbackPrefix.TOPIC_RANGE}1_{total_pages}'
                )
            )
        footer.append(
            pyrogram.types.RichMessageButton(
                text=BotButton.RETURN,
                callback_data=BotCallbackText.DOWNLOAD_CHAT_TOPIC_FILTER
            )
        )
        keyboard.append(pyrogram.types.InputRichBlockButtons(buttons=footer))
        return keyboard
