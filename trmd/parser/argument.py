# coding=UTF-8
# Author:Gentlesprite
# Software:PyCharm
# File:argument.py
import argparse

from trmd.language import _
from trmd import (
    VERSION_SEMVER,
    SOFTWARE_SHORT_NAME,
    TestLevel
)
from trmd.enums import WebMeta


class Arguments:
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.add_argument(
            '-h', '--help',
            action='help',
            default=argparse.SUPPRESS,
            help=_('Show help')
        )
        self.add_argument(
            '-v', '--version',
            action='version',
            version=f'{SOFTWARE_SHORT_NAME} {VERSION_SEMVER}',
            default=argparse.SUPPRESS,
            help=_('Show version information')
        )
        self.add_argument(
            '-c', '--config',
            type=str,
            required=False,
            default='',
            help=_('Set the path to the user configuration file')
        )
        self.add_argument(
            '-s', '--session',
            type=str,
            required=False,
            default='',
            help=_('Set the path to the session file')
        )
        self.add_argument(
            '-t', '--temp',
            type=str,
            required=False,
            default='',
            help=_('Set the path to the runtime cache')
        )
        self.add_argument(
            '-p', '--port',
            type=int,
            nargs='?',
            metavar='PORT',
            const=WebMeta.DEFAULT_PORT,
            default=WebMeta.DEFAULT_PORT,
            help=_('Set the web panel port')
        )
        self.add_argument(
            '-l', '--language',
            type=str,
            required=False,
            default='',
            help=_('Set the interface language')
        )
        self.add_argument(
            '--test',
            nargs='?',
            const=TestLevel.INFO,
            default=False,
            help=argparse.SUPPRESS
        )
