# coding=UTF-8
# Author:Gentlesprite
# Software:PyCharm
# File:table.py
from trmd import (
    log,
    console
)
from trmd.language import _
from trmd.utils import is_docker
from trmd.types import (
    DownloadTask,
    UploadTask
)
from trmd.handlers.callback_context import CallbackContext
from trmd.handlers.callback_handler import CallbackHandler
from trmd.enums import BotCallbackText


class TableHandler(CallbackHandler):
    exact = (
        BotCallbackText.LINK_TABLE,
        BotCallbackText.COUNT_TABLE,
        BotCallbackText.UPLOAD_TABLE,
        BotCallbackText.TOGGLE_LINK_TABLE,
        BotCallbackText.TOGGLE_COUNT_TABLE,
        BotCallbackText.TOGGLE_UPLOAD_TABLE,
        BotCallbackText.EXPORT_LINK_TABLE,
        BotCallbackText.EXPORT_COUNT_TABLE,
        BotCallbackText.EXPORT_UPLOAD_TABLE
    )

    async def handle(self, ctx: CallbackContext) -> None:
        downloader = ctx.downloader
        query = ctx.query
        kb = ctx.kb
        data = ctx.data
        if data in (BotCallbackText.LINK_TABLE, BotCallbackText.COUNT_TABLE, BotCallbackText.UPLOAD_TABLE):
            prompt_string = ''
            false_text = ''
            choice = ''
            res = None
            if data == BotCallbackText.LINK_TABLE:
                prompt_string = _('link statistics table')
                false_text = _('🌫️No links to count.')
                choice = BotCallbackText.EXPORT_LINK_TABLE
                res = downloader.statistical_table.print_link_table(DownloadTask.TASKS, as_panels=True)
            elif data == BotCallbackText.COUNT_TABLE:
                prompt_string = _('count statistics table')
                false_text = _('🌫️No downloads yet.')
                choice = BotCallbackText.EXPORT_COUNT_TABLE
                res = downloader.statistical_table.print_count_table(as_panels=True)
            elif data == BotCallbackText.UPLOAD_TABLE:
                prompt_string = _('upload statistics table')
                false_text = _('🌫️No uploads yet.')
                choice = BotCallbackText.EXPORT_UPLOAD_TABLE
                res = downloader.statistical_table.print_upload_table(UploadTask.TASKS, as_panels=True)
            if res:
                table_blocks = [panel.to_rich_table() for panel in res]
                table_chars = sum(
                    len(str(cell.text)) for block in table_blocks
                    for row in block.cells for cell in row
                )
                if table_chars <= 30000:
                    # 未超限:表格块与按钮同一条消息编辑原菜单。
                    await kb.choice_export_table_button(choice=choice, table_blocks=table_blocks)
                else:
                    # 超限:降级为markdown分片发送,按钮单独一条rich消息。
                    if data == BotCallbackText.LINK_TABLE:
                        chunks = downloader.statistical_table.print_link_table(DownloadTask.TASKS)
                    elif data == BotCallbackText.COUNT_TABLE:
                        chunks = downloader.statistical_table.print_count_table()
                    else:
                        chunks = downloader.statistical_table.print_upload_table(UploadTask.TASKS)
                    await downloader.send_rich_table(message=query.message, chunks=chunks)
                    await kb.choice_export_table_button(choice=choice)
                return None
            elif res is False:
                await kb.back_table_button(text=false_text)
                return None
            else:
                await kb.back_table_button(
                    text=_('❌`{prompt_string}` printing failed.\n(see the terminal for details)').format(
                        prompt_string=prompt_string
                    ))
                return None
        elif data in (
                BotCallbackText.TOGGLE_LINK_TABLE,
                BotCallbackText.TOGGLE_COUNT_TABLE,
                BotCallbackText.TOGGLE_UPLOAD_TABLE
        ):
            if data == BotCallbackText.TOGGLE_LINK_TABLE:
                await self.__toggle_export_table(ctx, 'link')
            elif data == BotCallbackText.TOGGLE_COUNT_TABLE:
                await self.__toggle_export_table(ctx, 'count')
            elif data == BotCallbackText.TOGGLE_UPLOAD_TABLE:
                await self.__toggle_export_table(ctx, 'upload')
        elif data in (
                BotCallbackText.EXPORT_LINK_TABLE,
                BotCallbackText.EXPORT_COUNT_TABLE,
                BotCallbackText.EXPORT_UPLOAD_TABLE
        ):
            prompt_string = ''
            folder = ''
            res = False
            if data == BotCallbackText.EXPORT_LINK_TABLE:
                prompt_string = _('link statistics table')
                folder = 'DownloadRecordForm'
                res = downloader.statistical_table.print_link_table(link_tasks=DownloadTask.TASKS, export=True,
                                                                    only_export=True)
            elif data == BotCallbackText.EXPORT_COUNT_TABLE:
                prompt_string = _('count statistics table')
                folder = 'DownloadRecordForm'
                res = downloader.statistical_table.print_count_table(export=True, only_export=True)
            elif data == BotCallbackText.EXPORT_UPLOAD_TABLE:
                prompt_string = _('upload statistics table')
                folder = 'UploadRecordForm'
                res = downloader.statistical_table.print_upload_table(upload_tasks=UploadTask.TASKS, export=True,
                                                                      only_export=True)
            if res:
                folder = 'form' if is_docker() else folder
                await kb.back_table_button(text=_(
                    '✅`{prompt_string}` has been sent to your 「terminal」 and 「exported」 as a table.\n(Check the `{folder}` folder in the software directory)').format(
                    prompt_string=prompt_string,
                    folder=folder
                ))
                return None
            elif res is False:
                await kb.back_table_button(text=_('🌫️No links to count.'))
                return None
            else:
                await kb.back_table_button(
                    text=_('❌`{prompt_string}` export failed.\n(see the terminal for details)').format(
                        prompt_string=prompt_string
                    ))
                return None

    @staticmethod
    async def __toggle_export_table(ctx: CallbackContext, table_type: str) -> None:
        downloader = ctx.downloader
        kb = ctx.kb
        export_config = downloader.gc.config.get('export_table')
        export_config[table_type] = not export_config.get(table_type)
        if table_type == 'link':
            t_t = _('link statistics table')
        elif table_type == 'count':
            t_t = _('count statistics table')
        elif table_type == 'upload':
            t_t = _('upload statistics table')
        else:
            t_t = _('statistics table')
        s_t = _('Enable') if export_config.get(table_type) else _('Disabled')
        t_p = _('Export {t_t} on exit {s_t}.').format(t_t=t_t, s_t=s_t)
        console.log(t_p, style='#FF4689')
        log.info(t_p)
        downloader.gc.save_config(downloader.gc.config)
        await kb.toggle_table_button(config=downloader.gc.config, choice=table_type)
