# coding=UTF-8
# Author:Gentlesprite
# Software:PyCharm
# File:response_unauthorized.py
class ResponseUnauthorized:
    def _response_unauthorized(self) -> None:
        """返回需要认证的响应。
        不下发 WWW-Authenticate:否则浏览器会弹出系统自带的账号密码框,
        无法套用页面风格;改由前端展示毛玻璃登录卡片。"""
        self.send_response(401)
        self.send_header('Content-Length', '0')
        self.end_headers()
