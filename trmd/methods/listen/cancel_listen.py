# coding=UTF-8
# Author:Gentlesprite
# Software:PyCharm
# File:cancel_listen.py
import pyrogram
from pyrogram.types.messages_and_media import ReplyParameters

from trmd import (
    log,
    console
)
from trmd.language import _
from trmd.utils import rich_text
from trmd.enums import (
    BotButton,
    BotCallbackText
)


class CancelListen:
    async def cancel_listen(
            self,
            client: pyrogram.Client,
            message: pyrogram.types.Message,
            link: str,
            command: str,
            from_web: bool = False
    ):
        args: list = link.split()
        forward_emoji = ' ➡️ '
        named_link: str = link if len(args) == 1 else forward_emoji.join(args)
        if from_web:  # 网页面板发起的移除,直接删除监听,不再发送二次确认按钮。
            if command == '/listen_download':
                self.client.remove_handler(self.listen_download_chat.get(link))
                self.listen_download_chat.pop(link, None)
                p: str = _('Listen-and-download removed, channel link: "{link}".').format(link=link)
                log.info(_('{prefix}Current listen download info: "{info}".').format(
                    prefix=p, info=list(self.listen_download_chat)))
            else:
                self.client.remove_handler(self.listen_forward_chat.get(link))
                self.listen_forward_chat.pop(link, None)
                rule: str = ' -> '.join(args)
                p: str = _('Listen-and-forward removed, forward rule: "{rule}".').format(rule=rule)
                log.info(_('{prefix}Current listen-and-forward info: "{info}".').format(
                    prefix=p,
                    info=list(self.listen_forward_chat)
                ))
            console.log(p, style='#FF4689')
            await client.send_rich_message(
                chat_id=message.from_user.id,
                reply_parameters=ReplyParameters(message_id=message.id),
                rich_message=pyrogram.types.InputRichMessage(
                    blocks=[
                        pyrogram.types.InputRichBlockParagraph(text=rich_text(f'{named_link}')),
                        pyrogram.types.InputRichBlockButtons(buttons=[
                            pyrogram.types.RichMessageButton(
                                BotButton.ALREADY_REMOVE,
                                callback_data=BotCallbackText.NULL
                            )
                        ])
                    ],
                    skip_entity_detection=True
                )
            )
            return None
        bot_message = await client.send_rich_message(
            chat_id=message.from_user.id,
            reply_parameters=ReplyParameters(message_id=message.id),
            rich_message=pyrogram.types.InputRichMessage(
                blocks=[
                    pyrogram.types.InputRichBlockParagraph(text=rich_text(_(
                        '`{named_link}`\n🚛Already in the listening list.'
                    ).format(named_link=named_link))),
                    pyrogram.types.InputRichBlockButtons(buttons=[
                        pyrogram.types.RichMessageButton(
                            BotButton.DROP,
                            callback_data=f'{BotCallbackText.REMOVE_LISTEN_DOWNLOAD} {link}' if command == '/listen_download' else BotCallbackText.REMOVE_LISTEN_FORWARD
                        )
                    ])
                ],
                skip_entity_detection=True
            )
        )
        if command == '/listen_forward':
            self.cd.set(bot_message.id, {
                'link': link
            })
