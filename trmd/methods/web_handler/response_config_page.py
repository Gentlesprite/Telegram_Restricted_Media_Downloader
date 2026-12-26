# coding=UTF-8
# Author:Gentlesprite
# Software:PyCharm
# File:response_config_page.py
import json
import os

from trmd import VERSION_WITH_COMMIT
from trmd.enums import (
    WebMeta,
    DownloadType,
    SaveDirectoryPrefix
)
from trmd.methods.web_handler.base import WebHandlerBase
from trmd.methods.web_server import WebMethods as Web


class ResponseConfigPage:
    def _response_config_page(self, web: 'Web') -> None:
        """返回注入了配置预填数据的向导首页,未认证时标记前端展示登录卡片。"""
        with open(file=os.path.join(web.template_directory, WebMeta.CONFIG_FILE), mode='rb') as f:
            body: bytes = f.read()
        authed: bool = web.check_session(self._get_cookie())
        if not authed:
            body = WebHandlerBase.replace_body_tag(body, WebHandlerBase.CONFIG_LOGIN_BODY)
        data: dict = {} if not authed else {
            'config': web.config_guide.initial,
            'last_record': web.config_guide.last_record,
            'download_types': list(DownloadType()),
            'prefixes': list(SaveDirectoryPrefix()),
            'defaults': {
                'save_directory': os.path.join(os.getcwd(), 'downloads'),
                'links': os.path.join(os.getcwd(), 'links.txt'),
                'session_directory': web.config_guide.user_config.WORK_DIRECTORY,
                'temp_directory': web.config_guide.user_config.TEMP_DIRECTORY
            },
            'version': VERSION_WITH_COMMIT,
            'system_proxy': web.config_guide.get_system_proxy()
        }
        payload: str = json.dumps(data, ensure_ascii=False).replace('<', '\\u003c')
        body = body.replace(b'__CONFIG_DATA__', payload.encode('UTF-8'))
        self._response_body(body=body, content_type='text/html; charset=utf-8')
