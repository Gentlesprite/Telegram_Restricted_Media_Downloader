# coding=UTF-8
# Author:Gentlesprite
# Software:PyCharm
# File:config_do_get.py
import json

from urllib.parse import urlparse

from trmd.methods.web_server import WebMethods as Web


class ConfigDoGet:
    def config_do_get(self, web: 'Web') -> None:
        """处理配置向导模式的GET请求,复用主面板的认证、静态资源与翻译机制。"""
        path: str = urlparse(self.path).path
        if path == '/login':
            self.response_login_link()
            return
        if path in ('/', '/index.html', '/config.html'):
            self.response_config_page(web)
            return
        if path == '/api/config/system_proxy':
            if self.check_auth() is False:  # noqa.
                return
            system_proxy = web.config_guide.get_system_proxy()
            self.response_body(
                body=json.dumps({'status': bool(system_proxy), 'system_proxy': system_proxy},
                                ensure_ascii=False).encode(
                    'UTF-8'),
                content_type='application/json; charset=utf-8'
            )
            return
        self.response_static()
