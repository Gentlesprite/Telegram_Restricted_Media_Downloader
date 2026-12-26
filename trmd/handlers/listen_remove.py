# coding=UTF-8
# Author:Gentlesprite
# Software:PyCharm
# File:listen_remove.py
import pyrogram
from pyrogram.errors.exceptions.bad_request_400 import MessageNotModified

from trmd import (
    log,
    console
)
from trmd.language import _
from trmd.utils import rich_text
from trmd.handlers.callback_context import CallbackContext
from trmd.handlers.callback_handler import CallbackHandler
from trmd.methods.keyboard.single_button import SingleButton
from trmd.enums import (
    BotButton,
    BotCallbackText
)


class ListenRemoveHandler(CallbackHandler):
    exact = (BotCallbackText.REMOVE_LISTEN_FORWARD,)
    prefixes = (BotCallbackText.REMOVE_LISTEN_DOWNLOAD,)

    async def handle(self, ctx: CallbackContext) -> None:
        downloader = ctx.downloader
        query = ctx.query
        data = ctx.data
        if data.startswith(BotCallbackText.REMOVE_LISTEN_DOWNLOAD):
            args = data.split()
            link = args[1]
            downloader.client.remove_handler(downloader.listen_download_chat.get(link))
            downloader.listen_download_chat.pop(link)
            downloader.listen_download_owner.pop(link, None)
            try:
                await query.message.edit_text(
                    rich_message=pyrogram.types.InputRichMessage(
                        blocks=[
                            pyrogram.types.InputRichBlockParagraph(
                                text=rich_text(link)
                            ),
                            *SingleButton.single_button(
                                text=BotButton.ALREADY_REMOVE, callback_data=BotCallbackText.NULL
                            )
                        ],
                        skip_entity_detection=True
                    )
                )
            except MessageNotModified:
                pass
            p = _('Listen-and-download removed, channel link: "{link}".').format(link=link)
            console.log(p, style='#FF4689')
            log.info(_('{prefix}Current listen download info: "{info}".').format(
                prefix=p,
                info=list(downloader.listen_download_chat)
            ))
            return None
        meta = downloader.cd.data.pop(query.message.id, None)
        if not isinstance(meta, dict):
            return None
        link = meta.get('link')
        downloader.client.remove_handler(downloader.listen_forward_chat.get(link))
        downloader.listen_forward_chat.pop(link)
        downloader.listen_forward_owner.pop(link, None)
        m = link.split()
        joined = ' -> '.join(m)
        p = _('Listen-and-forward removed, forward rule: "{rule}".').format(rule=joined)
        try:
            await query.message.edit_text(
                rich_message=pyrogram.types.InputRichMessage(
                    blocks=[
                        pyrogram.types.InputRichBlockParagraph(
                            text=rich_text(' ➡️ '.join(m))
                        ),
                        *SingleButton.single_button(
                            text=BotButton.ALREADY_REMOVE, callback_data=BotCallbackText.NULL
                        )
                    ],
                    skip_entity_detection=True
                )
            )
        except MessageNotModified:
            pass
        console.log(p, style='#FF4689')
        log.info(_('{prefix}Current listen-and-forward info: "{info}".').format(
            prefix=p,
            info=list(downloader.listen_forward_chat)
        ))
