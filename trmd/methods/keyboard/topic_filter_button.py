# coding=UTF-8
# Author:Gentlesprite
# Software:PyCharm
# File:topic_filter_button.py
import pyrogram

from trmd.language import _
from trmd.enums import (
    BotButton,
    BotCallbackText,
    BotCallbackPrefix
)


class TopicFilterButton:
    @staticmethod
    def topic_filter_button(
            topic: dict,
            page: int = 1,
            per_row: int = 2,
            rows_per_page: int = 3
    ):
        """按话题id生成开关按钮,每行per_row个、每页最多rows_per_page排,多页时追加翻页排,默认全部开启。

        返回(键盘, 收敛后的页码, 总页数):页码越界时由本方法统一收敛,调用方直接用返回值存储,
        保证配置里的页码与界面实际渲染的页码一致;总页数供页码选择面板复用,避免另算一套分页常量。
        """
        per_page = per_row * rows_per_page
        # 按话题id数值升序排列,与__filter_prompt提示文案的展示顺序一致;
        # topic来自get_forum_topics的返回顺序,并非按id排序,直接list(topic)会让按钮看起来是乱的。
        topic_keys = sorted(topic, key=lambda _key: int(_key.split('(')[0]))
        total_pages = max(1, (len(topic_keys) + per_page - 1) // per_page)
        # 话题数量在会话内可能被重新探测,页码越界时收敛到合法范围,避免渲染空页。
        page = max(1, min(page, total_pages))
        start = (page - 1) * per_page
        keyboard = []
        page_keys = topic_keys[start:start + per_page]
        for index in range(0, len(page_keys), per_row):
            row = []
            for topic_key in page_keys[index:index + per_row]:
                mark = '✅' if topic[topic_key] else '❌'
                topic_id = topic_key.split('(')[0]
                row.append(
                    pyrogram.types.RichMessageButton(
                        text=f'{mark}{topic_key}',
                        callback_data=f'{BotCallbackPrefix.TOGGLE_TOPIC}{topic_id}'
                    )
                )
            keyboard.append(pyrogram.types.InputRichBlockButtons(buttons=row))
        # 单个批量开关放在话题按钮与翻页排之间,跨页作用于全部话题,减少逐个点击的步骤。
        # 只剩一个开启(即"全部关闭保留1"的结果态)时显示为"全部打开",其余状态为"全部关闭",
        # 点击后在两态间互相切换;话题数<=1时不渲染,避免出现点了无反应的死按钮。
        if len(topic) > 1:
            only_one_enabled: bool = list(topic.values()).count(True) == 1
            keyboard.append(
                pyrogram.types.InputRichBlockButtons(buttons=[
                    pyrogram.types.RichMessageButton(
                        text=BotButton.ENABLE_ALL if only_one_enabled else _(
                            '{disable_all} (but keep the topic with id 1)').format(
                            disable_all=BotButton.DISABLE_ALL
                        ),
                        callback_data=(BotCallbackText.TOPIC_ENABLE_ALL if only_one_enabled
                                       else BotCallbackText.TOPIC_DISABLE_ALL)
                    )
                ])
            )
        if total_pages > 1:
            keyboard.append(
                pyrogram.types.InputRichBlockButtons(buttons=[
                    pyrogram.types.RichMessageButton(
                        text=BotButton.TOPIC_PREV_PAGE,
                        # 第一页点上一页循环到最后一页,避免停在原地无反馈。
                        callback_data=f'{BotCallbackPrefix.TOPIC_PAGE}{page - 1 if page > 1 else total_pages}'
                    ),
                    pyrogram.types.RichMessageButton(
                        text=BotButton.TOPIC_PAGE_INFO.format(page=page, total=total_pages),
                        callback_data=f'{BotCallbackPrefix.TOPIC_RANGE}1_{total_pages}'
                    ),
                    pyrogram.types.RichMessageButton(
                        text=BotButton.TOPIC_NEXT_PAGE,
                        # 最后一页点下一页循环到第一页,避免停在原地无反馈。
                        callback_data=f'{BotCallbackPrefix.TOPIC_PAGE}{page + 1 if page < total_pages else 1}'
                    )
                ])
            )
        keyboard.append(
            pyrogram.types.InputRichBlockButtons(buttons=[
                pyrogram.types.RichMessageButton(
                    text=BotButton.RETURN,
                    callback_data=BotCallbackText.DOWNLOAD_CHAT_FILTER
                )
            ])
        )
        return keyboard, page, total_pages
