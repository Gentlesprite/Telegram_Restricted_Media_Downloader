# coding=UTF-8
# Author:Gentlesprite
# Software:PyCharm
# File:response_mo.py
import os

from trmd import log
from trmd.language import (
    _,
    lang,
    Language
)


class ResponseMo:
    def _response_mo(self) -> None:
        """返回当前语言的翻译二进制,前端解析后用于界面文案。文件缺失时返回空内容由前端回退。"""
        body: bytes = b''
        if lang.language != Language.DEFAULT:
            mo_path: str = os.path.join(Language.LOCALE_DIRECTORY, lang.language, 'LC_MESSAGES', 'trmd.mo')
            try:
                with open(file=mo_path, mode='rb') as f:
                    body = f.read()
            except OSError as e:
                log.warning(_('Failed to read web file "{file_path}" due to "{error}"').format(
                    file_path=mo_path, error=e
                ))
        self._response_body(body=body, content_type='application/octet-stream')
