# coding=UTF-8
# Author:Gentlesprite
# Software:PyCharm
# File:config_do_post.py
import json

from urllib.parse import urlparse

from trmd.methods.web_server import WebMethods as Web


class ConfigDoPost:
    def _config_do_post(self, web: 'Web') -> None:
        """处理配置向导模式的POST请求,复用主面板的登录与认证机制。"""
        path: str = urlparse(self.path).path
        if path == '/api/login':
            self._response_login()  # 登录接口本身不能被认证拦截。
            return
        if self._check_auth() is False:  # noqa.
            return
        payload: dict = self._read_json()
        if path == '/api/config/submit':
            config, errors = web.config_guide.validate(payload)
            if errors:
                self._response_body(
                    body=json.dumps({'status': False, 'errors': errors}, ensure_ascii=False).encode('UTF-8'),
                    content_type='application/json; charset=utf-8'
                )
                return
            web.config_guide.save(config)
            self._response_body(
                body=json.dumps({'status': True}, ensure_ascii=False).encode('UTF-8'),
                content_type='application/json; charset=utf-8'
            )
            return
        self.send_error(404)
