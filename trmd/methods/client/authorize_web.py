# coding=UTF-8
# Author:Gentlesprite
# Software:PyCharm
# File:authorize_web.py
import pyrogram


class AuthorizeWeb:
    @staticmethod
    async def authorize_web(login) -> pyrogram.types.User:
        """等待网页面板完成授权,再按标准流程初始化客户端并返回用户。"""
        await login.wait_ready()
        await login.client.start(use_qr=False)
        return login.client.me
