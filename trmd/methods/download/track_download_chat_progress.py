# coding=UTF-8
# Author:Gentlesprite
# Software:PyCharm
# File:track_download_chat_progress.py
import asyncio

from typing import Union

import pyrogram
from pyrogram.errors import (
    FloodWait,
    FloodPremiumWait
)
from pyrogram.errors.exceptions.bad_request_400 import MessageNotModified

from trmd import log
from trmd.language import _
from trmd.bot import (
    Bot,
    KeyboardButton
)
from trmd.types import DownloadTask
from trmd.stdio import ConnectionStatus
from trmd.utils import (
    safe_length,
    rich_text,
    flip_emoji
)
from trmd.enums import (
    Emoji,
    BotButton,
    BotCallbackText,
    DownloadStatus
)


class TrackDownloadChatProgress:
    async def track_download_chat_progress(
            self,
            links: list,
            bot_message: pyrogram.types.Message,
            base_text: str,
            message_count: int,
            comment_count: int,
            matched_file_count: int,
            total_count: int
    ) -> None:
        """后台跟踪/download_chat已入队任务的真实完成度,持续刷新内联键盘进度条。

        进度基于任务成员状态(member_info)统计:完成/失败/跳过均为终态,重试会把成员重新置为
        pending,天然满足"队列还有任务进度就不走完";不用member_num/complete_num比值判定
        (重试会使member_num膨胀,进度将永远到不了100%)。
        本协程独立运行,任何异常仅记日志后退出,绝不冒泡,更不影响已入队下载任务的执行。
        """
        # 与create_download_task登记TASKS的键对齐:字符串链接原样;Message对象(其link为空才
        # 会以对象形式入列)按其link或id登记。去重并保持顺序,避免同键重复计数。
        task_keys: list = []
        for _link in links:
            if isinstance(_link, pyrogram.types.Message):
                task_keys.append(str(_link.link if getattr(_link, 'link', None) else _link.id))
            else:
                task_keys.append(str(_link))
        task_keys = list(dict.fromkeys(task_keys))
        last_update_time: float = 0
        update_interval: float = 5.0  # 基准更新间隔(秒),实际间隔按并发tracker数与消息总量动态放大。
        edit_fail_count: int = 0  # 连续编辑失败计数,超过上限视为消息已失效,停止跟踪。
        sandglass: str = '⏳'  # 当前沙漏图标,仅在完成进度实际增长时切换,避免无意义的频繁翻转。
        last_done: int = 0  # 记录上次编辑时的已完成数,初值0避免首帧done=0时0>-1误翻转成⌛。
        while True:
            try:
                total: int = 0
                done: int = 0
                for key in task_keys:
                    task: Union[DownloadTask, None] = DownloadTask.get(key)
                    if task is None:  # 任务已被清理(如整链接被移除),视为已结束。
                        continue
                    for member in task.member_info.values():
                        total += 1
                        if member.get('state') not in (DownloadStatus.PENDING, DownloadStatus.DOWNLOADING):
                            done += 1
                finished: bool = total == 0 or done >= total
                # 消息总量越大下载耗时越长,按实际成员数每满1百条将编辑间隔放大一档,降低长任务编辑消息的FloodWait风险。
                count_scale: int = max(1, (total + 99) // 100)
                interval: float = min(
                    safe_length(self.chat_progress_trackers, default=1) * update_interval * count_scale,
                    600.0
                )
                current_time = asyncio.get_event_loop().time()
                if finished or current_time - last_update_time >= interval:
                    if total == 0:
                        progress_text: str = _('⭐️This download round has finished (tasks were cleared or cancelled).')
                    else:
                        # 仅当已完成数较上次编辑时实际增长,才翻转沙漏图标,否则保持原图标。
                        sandglass = flip_emoji(sandglass, advanced=done > last_done, emoji=Emoji.HOURGLASS)
                        last_done = done
                        progress_text: str = (
                            _('⭐️[{done}/{total}] Download task {status}.\n{sandglass}{progress}').format(
                                done=done,
                                total=total,
                                status=_('Completed') if finished else _('In progress'),
                                sandglass=sandglass,
                                progress=self.pb.bot(done, total)
                            )
                        )
                    try:
                        await bot_message.edit_text(
                            rich_message=pyrogram.types.InputRichMessage(
                                blocks=[
                                    pyrogram.types.InputRichBlockParagraph(text=rich_text(_(
                                        '{text}\n🔎 Matched messages: {messages} (media: {media}), comments: {comments}, total: {total}.\n{progress}'
                                    ).format(
                                        text=base_text,
                                        messages=message_count,
                                        media=matched_file_count,
                                        comments=comment_count,
                                        total=total_count,
                                        progress=progress_text
                                    ))),
                                    *KeyboardButton.single_button(
                                        text=BotButton.DOWNLOAD_TASK_DONE if finished else BotButton.DOWNLOAD_TASK_DOING,
                                        callback_data=BotCallbackText.NULL
                                    )
                                ],
                                skip_entity_detection=True
                            )
                        )
                    except MessageNotModified:
                        last_update_time = current_time  # 文本本就相同,属良性no-op,按成功处理避免忙等。
                    except (FloodWait, FloodPremiumWait) as _e:
                        ConnectionStatus.enter_flood(
                            _('[{client_name}] Too many requests to edit the message, wait {seconds} seconds before continuing.').format(
                                client_name=self.client.name,
                                seconds=_e.value
                            )
                        )
                        await asyncio.sleep(_e.value)
                        ConnectionStatus.leave_flood()
                        continue  # 不刷新时间戳,下轮继续尝试编辑。
                    except Exception as _e:
                        # 编辑失败(消息被删/无权限等)只记日志:进度展示是纯附加功能,绝不能影响下载。
                        edit_fail_count += 1
                        log.info(
                            _('During the /download_chat command, failed to update the download progress message, skipped this update due to "{error}"').format(
                                error=_e
                            ))
                        if edit_fail_count >= 5:
                            log.warning(
                                _('Failed to update /download_chat progress messages multiple times; tracking stopped (downloads are unaffected).'))
                            return
                    else:
                        last_update_time = current_time
                        edit_fail_count = 0
                if finished:
                    return
                await asyncio.sleep(update_interval)  # 固定基准值而非动态间隔,保证finished终态检测每秒一次。
            except asyncio.CancelledError:
                raise
            except Exception as e:
                # 兜底:跟踪逻辑自身出错时静默退出并记日志,绝不冒泡影响下载。
                log.warning(
                    _('Unexpected error tracking /download_chat progress, tracking stopped (does not affect download) due to "{error}"').format(
                        error=e
                    )
                )
                return
