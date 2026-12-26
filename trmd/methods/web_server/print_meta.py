# coding=UTF-8
# Author:Gentlesprite
# Software:PyCharm
# File:print_meta.py
from trmd.language import _
from trmd.stdio import PanelTable
from trmd.enums import WebMeta


class PrintMeta:
    def print_meta(self) -> None:
        """打印网页面板的访问信息。"""
        PanelTable(
            title=_('Web config'),
            header=(_('Attribute'), _('Content')),
            data=[
                [_('Port'), self.port],
                [_('Username'), self.username],
                [_('Password'), self.password],
                [_('Link'), f'{WebMeta.PROTOCOL}://{self.LOCAL_IP}:{self.port}'],
                [_('Passwordless login link'),
                 f'{WebMeta.PROTOCOL}://{self.LOCAL_IP}:{self.port}/login?token={self.token}']
            ],
            show_lines=True
        ).print_meta()
