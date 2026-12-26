# coding=UTF-8
# Author:Gentlesprite
# Software:PyCharm
# File:listen_info.py
from typing import (
    List,
    Union
)

import pyrogram
from pyrogram.errors.exceptions.bad_request_400 import MessageNotModified
from pyrogram.types.messages_and_media import ReplyParameters

from trmd.language import _
from trmd.utils import rich_text


class ListenInfo:
    async def listen_info(
            self,
            client: pyrogram.Client,
            message: pyrogram.types.Message,
            target: Union[int, None] = None,
            edit_message: Union[pyrogram.types.Message, None] = None
    ):
        if not self.listen_forward_chat and not self.listen_download_chat:
            if edit_message is not None:
                try:
                    await edit_message.edit_text(
                        rich_message=pyrogram.types.InputRichMessage(
                            blocks=[
                                pyrogram.types.InputRichBlockSectionHeading(
                                    text=_('🌫️No channels are being monitored.'),
                                    size=3
                                ),
                                *self.menu_keyboard('listen')
                            ],
                            skip_entity_detection=True
                        )
                    )
                except MessageNotModified:
                    pass
            else:
                await client.send_rich_message(
                    chat_id=target if target is not None else message.from_user.id,
                    reply_parameters=ReplyParameters(message_id=message.id),
                    rich_message=pyrogram.types.InputRichMessage(
                        blocks=[
                            pyrogram.types.InputRichBlockSectionHeading(
                                text=_('🌫️No channels are being monitored.'),
                                size=3
                            ),
                            *self.menu_keyboard('listen')
                        ],
                        skip_entity_detection=True
                    )
                )
        else:
            listen_blocks: List[pyrogram.types.InputRichBlock] = []
            if self.listen_download_chat:
                download_cells = [
                                     [pyrogram.types.RichBlockTableCell(
                                         text=_('Channel'),
                                         is_header=True
                                     )]
                                 ] + [
                                     [pyrogram.types.RichBlockTableCell(text=rich_text(link))]
                                     for link in self.listen_download_chat
                                 ]
                listen_blocks.append(pyrogram.types.InputRichBlockSectionHeading(
                    text=rich_text(_('🕵️Listen download')),
                    size=1
                ))
                listen_blocks.append(pyrogram.types.InputRichBlockTable(
                    cells=download_cells,
                    is_bordered=True,
                    is_striped=True
                ))
            if self.listen_forward_chat:
                forward_cells = [
                                    [
                                        pyrogram.types.RichBlockTableCell(text=_('Listening channel'), is_header=True),
                                        pyrogram.types.RichBlockTableCell(text=_('Forwarding channel'), is_header=True)
                                    ]
                                ] + [
                                    [
                                        pyrogram.types.RichBlockTableCell(text=rich_text(link.split()[0])),
                                        pyrogram.types.RichBlockTableCell(text=rich_text(link.split()[1]))
                                    ] if len(link.split()) == 2 else [
                                        pyrogram.types.RichBlockTableCell(text=rich_text(link)),
                                        pyrogram.types.RichBlockTableCell(text='')
                                    ]
                                    for link in self.listen_forward_chat
                                ]
                listen_blocks.append(pyrogram.types.InputRichBlockSectionHeading(
                    text=rich_text(_('📲Listen forward')),
                    size=1
                ))
                listen_blocks.append(pyrogram.types.InputRichBlockTable(
                    cells=forward_cells,
                    is_bordered=True,
                    is_striped=True
                ))
            if edit_message is not None:
                try:
                    await edit_message.edit_text(
                        rich_message=pyrogram.types.InputRichMessage(
                            blocks=[
                                *listen_blocks,
                                *self.menu_keyboard('listen')
                            ],
                            skip_entity_detection=True
                        )
                    )
                except MessageNotModified:
                    pass
            else:
                await client.send_rich_message(
                    chat_id=target if target is not None else message.from_user.id,
                    reply_parameters=ReplyParameters(message_id=message.id),
                    rich_message=pyrogram.types.InputRichMessage(
                        blocks=[
                            *listen_blocks,
                            *self.menu_keyboard('listen')
                        ],
                        skip_entity_detection=True
                    )
                )
