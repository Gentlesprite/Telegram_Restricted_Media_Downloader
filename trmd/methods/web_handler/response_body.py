# coding=UTF-8
# Author:Gentlesprite
# Software:PyCharm
# File:response_body.py
from trmd import log
from trmd.language import _


class ResponseBody:
    def _response_body(self, body: bytes, content_type: str, status: int = 200) -> None:
        """返回指定内容的响应,status 用于登录失败时返回401。"""
        self.send_response(status)
        self.send_header('Content-Type', content_type)
        self.send_header('Content-Length', str(len(body)))
        self.send_header('Cache-Control', 'no-store')  # 禁用缓存,避免浏览器沿用旧页面。
        self._response_session_cookie()
        try:
            self.end_headers()
            self.wfile.write(body)
        except (ConnectionAbortedError, ConnectionResetError, BrokenPipeError) as e:
            log.info(_('Response write aborted by client due to "{error}"').format(error=e))
