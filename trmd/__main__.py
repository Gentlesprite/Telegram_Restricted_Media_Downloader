# coding=UTF-8
# Author:Gentlesprite.
# Software:PyCharm.
# Time:2026-12-18 00:00:00.
# File:__main__.py.
from trmd.parser import PARSE_ARGS  # noqa: F401.
from trmd.downloader import TelegramRestrictedMediaDownloader


def main() -> None:
    """控制台入口,供命令行与python -m调用。"""
    downloader = TelegramRestrictedMediaDownloader()
    downloader.run()


if __name__ == '__main__':
    main()
