# coding=UTF-8
# Author:Gentlesprite
# Software:PyCharm
# File:task_assign.py
from trmd.handlers.callback_context import CallbackContext
from trmd.handlers.callback_handler import CallbackHandler
from trmd.enums import BotCallbackText


class TaskAssignHandler(CallbackHandler):
    exact = (BotCallbackText.DOWNLOAD, BotCallbackText.DOWNLOAD_UPLOAD)

    async def handle(self, ctx: CallbackContext) -> None:
        downloader = ctx.downloader
        kb = ctx.kb
        query = ctx.query
        meta = downloader.cd.data.pop(ctx.query.message.id, None)
        if not isinstance(meta, dict):
            return None
        origin_link = meta.get('origin_link')
        target_link = meta.get('target_link')
        start_id = meta.get('start_id')
        end_id = meta.get('end_id')
        # 谁点击(创建)任务就反馈给谁:以点击者所在的那条消息作为反馈载体。
        feedback = query.message
        feedback.from_user = query.from_user
        feedback.text = f'/download {origin_link} {start_id} {end_id}'
        if ctx.data == BotCallbackText.DOWNLOAD:
            await downloader.get_download_link_from_bot(client=downloader.last_client, message=feedback)
        elif ctx.data == BotCallbackText.DOWNLOAD_UPLOAD:
            await downloader.get_download_link_from_bot(
                client=downloader.last_client,
                message=feedback,
                with_upload={
                    'link': target_link,
                    'file_name': None,
                    'with_delete': downloader.gc.upload_delete,
                    'send_as_media_group': True,
                    'owner': query.from_user.id
                }
            )
        await kb.task_assign_button()
