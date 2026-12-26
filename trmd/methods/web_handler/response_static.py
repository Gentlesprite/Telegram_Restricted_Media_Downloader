# coding=UTF-8
# Author:Gentlesprite
# Software:PyCharm
# File:response_static.py
import os
import mimetypes

from typing import Union
from urllib.parse import unquote

from pyrogram import __version__ as pyrogram_version  # noqa.

from trmd import (
    log,
    VERSION_WITH_COMMIT
)
from trmd.language import _
from trmd.enums import WebMeta
from trmd.methods.web_handler.base import WebHandlerBase
from trmd.methods.web_server import WebMethods as Web


class ResponseStatic:
    def _response_static(self) -> None:
        """返回网页模板与静态目录下的文件。"""
        web: Union[Web, None] = getattr(self.server, 'web', None)
        if web is None:
            self.send_error(404)
            return
        name: str = unquote(self.path.split('?')[0].lstrip('/'))
        if not name or name in Web.TEMPLATE_FILES:  # 根路径返回首页,登记的模板名称从模板目录取。
            root: str = os.path.abspath(web.template_directory)
            file_path: str = os.path.join(root, name or WebMeta.INDEX_FILE)
        else:
            root = os.path.abspath(web.static_directory)
            file_path = os.path.abspath(os.path.join(root, name))
        if os.path.commonpath([root, file_path]) != root:  # 禁止访问网页目录之外的文件。
            self.send_error(403)
            return
        if not os.path.isfile(file_path):
            self.send_error(404)
            return
        body: bytes = b''
        try:
            with open(file=file_path, mode='rb') as f:
                body = f.read()
        except OSError as e:
            log.warning(_('Failed to read web file "{file_path}" due to "{error}"').format(
                file_path=file_path,
                error=e
            ))
            self.send_error(404)
            return
        if os.path.basename(file_path) == WebMeta.INDEX_FILE:  # 首页需要替换标记与版本号。
            # body 在此处已确定赋值(正常路径来自文件读取,异常路径已在上方 return)。
            # 先取出基准内容到 page,后续替换均基于 page,避免在分支内回头读取 try 赋值的 body。
            page: bytes = body  # type: ignore[reportPossiblyUnboundVariable]
            tg_authorized = bool(web and web.state and web.state.authorized)
            session_ok = bool(not web or not web.username or web.check_session(self._get_cookie()))
            if self.first_login and tg_authorized:
                page = WebHandlerBase.replace_body_tag(page, WebHandlerBase.FIRST_LOGIN_BODY)
            elif web and (not tg_authorized or not session_ok):
                # Telegram已授权但面板已退出时只走账号密码卡片;未授权时走Telegram登录覆盖层。
                body_tag = (
                    WebHandlerBase.PASSWORD_LOGIN_BODY
                    if tg_authorized and web.state is not None and not web.state.granted
                    else WebHandlerBase.LOGIN_BODY
                )
                page = WebHandlerBase.replace_body_tag(page, body_tag)
            page = page.replace(
                WebHandlerBase.VERSION_PLACEHOLDER,
                f'{VERSION_WITH_COMMIT}'.encode('UTF-8')
            )
            page = page.replace(
                WebHandlerBase.PYROGRAM_PLACEHOLDER,
                f'{pyrogram_version}'.encode('UTF-8')
            )
            page = page.replace(  # 注入是否配置机器人,前端据此隐藏上传与监听侧边栏。
                WebHandlerBase.HAS_BOT_PLACEHOLDER,
                b'1' if (web and web.has_bot) else b'0'
            )
            page = page.replace(  # 注入记录数据库是否可用,前端据此展示记录侧边栏。
                WebHandlerBase.HAS_STORAGE_PLACEHOLDER,
                b'1' if (web and web.has_storage) else b'0'
            )
            body = page
        content_type: str = mimetypes.guess_type(file_path)[0] or 'application/octet-stream'
        if content_type.startswith('text/'):
            content_type: str = f'{content_type}; charset=utf-8'
        self._response_body(body=body, content_type=content_type)
