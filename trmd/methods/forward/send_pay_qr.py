# coding=UTF-8
# Author:Gentlesprite
# Software:PyCharm
# File:send_pay_qr.py
from typing import Union

import pyrogram

from trmd import log
from trmd.language import _
from trmd.stdio import (
    MetaData,
    Base64Image
)


class SendPayQr:
    @staticmethod
    async def send_pay_qr(
            client: pyrogram.Client,
            chat_id: Union[int, str]
    ) -> None:
        try:
            await client.send_rich_message(
                chat_id=chat_id,
                rich_message=pyrogram.types.InputRichMessage(
                    blocks=[
                        pyrogram.types.InputRichBlockSectionHeading(
                            text=_('💰Support author'),
                            size=1
                        ),
                        pyrogram.types.InputRichBlockList(items=[
                            pyrogram.types.InputRichBlockListItem(blocks=[
                                pyrogram.types.InputRichBlockParagraph(text=_('USDT TRC20:')),
                                pyrogram.types.InputRichBlockPreformatted(
                                    text=MetaData.USDT_TRC20,
                                    language='text'
                                )
                            ]),
                            pyrogram.types.InputRichBlockListItem(blocks=[
                                pyrogram.types.InputRichBlockParagraph(text=_('Alipay, WeChat:')),
                                pyrogram.types.InputRichBlockPhoto(
                                    photo=pyrogram.types.InputMediaPhoto(
                                        media=Base64Image.base64_to_binary_io(Base64Image.pay)
                                    )
                                )
                            ]),
                            pyrogram.types.InputRichBlockListItem(blocks=[
                                pyrogram.types.InputRichBlockParagraph(text=_('Afdian:')),
                                pyrogram.types.InputRichBlockParagraph(
                                    text=pyrogram.types.RichTextUrl(
                                        text=_('Click here'),
                                        url=MetaData.AFDIAN_URL
                                    )
                                )
                            ])
                        ]),
                        pyrogram.types.InputRichBlockFooter(
                            text=_('Your support keeps this project going.')
                        )
                    ]
                ),
                disable_notification=True
            )
        except Exception as e:
            log.info(_('Failed to send the support rich message due to "{error}"').format(error=e))
