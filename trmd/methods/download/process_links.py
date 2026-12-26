# coding=UTF-8
# Author:Gentlesprite
# Software:PyCharm
# File:process_links.py
import os
import sys

from typing import Union

from trmd import (
    log,
    console
)
from trmd.language import _


class ProcessLinks:
    def _process_links(self, link: Union[str, list]) -> Union[set, None]:
        """将链接(文本格式或链接)处理成集合。"""
        start_content: str = 'https://t.me/'
        links: set = set()
        if isinstance(link, str):
            if link.endswith('.txt') and os.path.isfile(link):
                with open(file=link, mode='r', encoding='UTF-8') as j:
                    _links: list = [content.strip() for content in j.readlines()]
                for i in _links:
                    if i.startswith(start_content):
                        links.add(i)
                        self.bot_task_link.add(i)
                    elif i == '' or i.startswith('#'):
                        continue
                    else:
                        log.warning(_('"{invalid_link}" is an invalid link, [Status]:Skip.').format(
                            invalid_link=i
                        ))
            elif link.startswith(start_content):
                links.add(link)
        elif isinstance(link, list):
            for i in link:
                _link: Union[set, None] = self._process_links(link=i)
                if _link is not None:
                    links.update(_link)
        if links:
            return links
        elif not self.user_config.bot_token:
            console.log(_('🔗 No valid link found, program exited.'), style='#FF4689')
            sys.exit(1)
        else:
            console.log(_('🔗 No valid link found.'), style='#FF4689')
            return None
