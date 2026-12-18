# coding=UTF-8
# Author:Gentlesprite
# Software:PyCharm
# Time:2026-12-19 01:53:53
# File:__main__.py
from trmd.parser import PARSE_ARGS  # noqa: F401.
from trmd.downloader import TelegramRestrictedMediaDownloader


def main():
    downloader = TelegramRestrictedMediaDownloader()
    downloader.run()


if __name__ == '__main__':
    main()
