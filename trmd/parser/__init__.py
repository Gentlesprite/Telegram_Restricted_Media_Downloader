# coding=UTF-8
# Author:Gentlesprite
# Software:PyCharm
# Time:2026-01-23 17:47:00
# File:__init__.py
import argparse

from trmd.language import _
from trmd.parser.argument import Arguments
from trmd.parser.help import Help

argparse._ = _


class TRMDArgumentParser(Arguments, Help, argparse.ArgumentParser):
    pass


PARSE_ARGS = TRMDArgumentParser(add_help=False).parse_args()
