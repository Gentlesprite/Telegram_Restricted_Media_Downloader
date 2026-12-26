# coding=UTF-8
# Author:Gentlesprite
# Software:PyCharm
# File:help.py
from typing import (
    List,
    Union
)

import pyrogram

from trmd import (
    __version__,
    __copyright__,
    __license__,
    VERSION_SEMVER,
    SOFTWARE_SHORT_NAME
)
from trmd.remote import rc
from trmd.language import _
from trmd.utils import (
    is_docker,
    check_update,
    rich_text
)
from trmd.enums import (
    Issues,
    WebMeta,
    BotCommandText
)


class Help:
    async def help(
            self,
            client: Union[pyrogram.Client, None] = None,
            message: Union[pyrogram.types.Message, None] = None,
            user_id: Union[int, None] = None
    ) -> Union[None, dict]:  # client与message都为None时,返回富文本块。
        web = getattr(self, 'web', None)  # 网页面板实例,用于展示认证信息。
        more_feature: bool = False
        if user_id is not None:
            uid = user_id
        elif message and message.from_user:
            uid = message.from_user.id
        else:
            uid = None
        if uid is None or not self.root or uid == self.root[0]:
            more_feature = True
        config: dict = rc.cached_config()
        update_version: str = check_update(  # 远程版本更高时返回该版本号,用于提示可更新。
            remote_version=config.get('version', __version__),
            local_version=__version__
        )
        version: str = f'{VERSION_SEMVER}({update_version}⬆)' if update_version else VERSION_SEMVER
        button_blocks = self.menu_keyboard(
            'main',
            is_root=(uid is None) or (not self.root) or (uid == self.root[0])
        )

        # 按原顺序组装命令列表,授权命令仅对管理员(more_feature)展示。
        command_items = [
            BotCommandText.HELP,
            BotCommandText.DOWNLOAD,
            BotCommandText.TABLE,
            BotCommandText.FORWARD,
            BotCommandText.EXIT,
            BotCommandText.LISTEN_DOWNLOAD,
            BotCommandText.LISTEN_FORWARD,
            BotCommandText.LISTEN_INFO,
            BotCommandText.UPLOAD,
            BotCommandText.UPLOAD_R,
            BotCommandText.DOWNLOAD_CHAT
        ]
        if more_feature:
            command_items.append(BotCommandText.AUTH)
        command_rows = []
        for item in command_items:
            # 按首个\n拆分:前半为说明,后半为语法示例(无\n则语法列为空)。
            _parts = item[1].split('\n', 1)
            _desc = _parts[0]
            _syntax = _parts[1] if len(_parts) > 1 else '–'
            command_rows.append([f'/{item[0]}', _desc, rich_text(_syntax)])

        blocks: List[pyrogram.types.InputRichBlock] = [
            pyrogram.types.InputRichBlockSectionHeading(
                text=f'💎{SOFTWARE_SHORT_NAME}',
                size=1
            ),
            pyrogram.types.InputRichBlockTable(
                cells=[
                    [
                        pyrogram.types.RichBlockTableCell(text=_('Attribute'), is_header=True),
                        pyrogram.types.RichBlockTableCell(text=_('Content'), is_header=True)
                    ],
                    [
                        pyrogram.types.RichBlockTableCell(text=_('Version')),
                        pyrogram.types.RichBlockTableCell(text=pyrogram.types.RichTextCode(version))
                    ],
                    [
                        pyrogram.types.RichBlockTableCell(text=_('Copyright')),
                        pyrogram.types.RichBlockTableCell(text=pyrogram.types.RichTextCode(
                            __copyright__.replace(' <https://github.com/Gentlesprite>', '')
                        ))
                    ],
                    [
                        pyrogram.types.RichBlockTableCell(text=_('License')),
                        pyrogram.types.RichBlockTableCell(text=pyrogram.types.RichTextCode(
                            _('Licensed under the terms of the {license}.').format(license=__license__)
                        ))
                    ]
                ],
                is_bordered=True,
                is_striped=True
            ),
            pyrogram.types.InputRichBlockSectionHeading(
                text=_('🎮️Available commands'),
                size=1
            ),
            pyrogram.types.InputRichBlockTable(
                cells=[
                          [
                              pyrogram.types.RichBlockTableCell(text=_('Command'), is_header=True),
                              pyrogram.types.RichBlockTableCell(text=_('Description'), is_header=True),
                              pyrogram.types.RichBlockTableCell(text=_('Syntax'), is_header=True)
                          ]
                      ] + [
                          [pyrogram.types.RichBlockTableCell(text=cell) for cell in row] for row in command_rows
                      ],
                is_bordered=True,
                is_striped=True
            )
        ]
        if web is not None:
            web_link: str = f'{WebMeta.PROTOCOL}://{web.LOCAL_IP}:{web.port}'
            login_link: str = f'{web_link}/login?token={web.token}'
            blocks.append(pyrogram.types.InputRichBlockSectionHeading(
                text=_('🌐Web configuration'),
                size=1
            ))
            blocks.append(pyrogram.types.InputRichBlockTable(
                cells=[
                    [
                        pyrogram.types.RichBlockTableCell(text=_('Attribute'), is_header=True),
                        pyrogram.types.RichBlockTableCell(text=_('Content'), is_header=True)
                    ],
                    [
                        pyrogram.types.RichBlockTableCell(text=_('Port')),
                        pyrogram.types.RichBlockTableCell(text=str(web.port))
                    ],
                    [
                        pyrogram.types.RichBlockTableCell(text=_('Username')),
                        pyrogram.types.RichBlockTableCell(text=pyrogram.types.RichTextCode(web.username))
                    ],
                    [
                        pyrogram.types.RichBlockTableCell(text=_('Password')),
                        pyrogram.types.RichBlockTableCell(text=pyrogram.types.RichTextCode(web.password))
                    ],
                    [
                        pyrogram.types.RichBlockTableCell(text=_('Link')),
                        pyrogram.types.RichBlockTableCell(text=pyrogram.types.RichTextUrl(text=web_link, url=web_link))
                    ],
                    [
                        pyrogram.types.RichBlockTableCell(text=_('Passwordless login link')),
                        pyrogram.types.RichBlockTableCell(
                            text=pyrogram.types.RichTextUrl(text=login_link, url=login_link))
                    ]
                ],
                is_bordered=True,
                is_striped=True
            ))
            if is_docker():
                blocks.append(pyrogram.types.InputRichBlockSectionHeading(
                    text=Issues.DOCKER_HOST_IP_TIP,
                    size=3
                ))
        if more_feature:
            blocks.append(pyrogram.types.InputRichBlockSectionHeading(
                text=_('✨Other features'),
                size=1
            ))
            blocks.append(pyrogram.types.InputRichBlockTable(
                cells=[
                    [
                        pyrogram.types.RichBlockTableCell(text=_('Function'), is_header=True),
                        pyrogram.types.RichBlockTableCell(text=_('Description'), is_header=True)
                    ],
                    [
                        pyrogram.types.RichBlockTableCell(text=_('📨 Forward message')),
                        pyrogram.types.RichBlockTableCell(text=rich_text(_(
                            'Forward messages of type `Video`, `Photo`, `Audio`, `Voice`, `GIF`, `Document`, `Video note`, or `Live photo` to me to create download tasks.')))
                    ]
                ],
                is_bordered=True,
                is_striped=True
            ))
        blocks.extend(button_blocks)
        if not all([client, message]):
            return {'blocks': blocks}
        await client.send_rich_message(
            chat_id=message.from_user.id,
            rich_message=pyrogram.types.InputRichMessage(
                blocks=blocks,
                skip_entity_detection=True
            )
        )
