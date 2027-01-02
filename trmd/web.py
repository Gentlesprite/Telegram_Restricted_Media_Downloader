# coding=UTF-8
# Author:Gentlesprite
# Software:PyCharm
# Time:2026-09-10 12:00:00
# File:web.py
import os
import io
import re
import sys
import json
import time
import math
import copy
import string
import random
import base64
import shutil
import socket
import secrets
import hashlib
import asyncio
import datetime
import mimetypes
import threading

from typing import Union
from sqlite3 import OperationalError
from asyncio import AbstractEventLoop
from urllib.parse import (
    unquote,
    urlparse,
    parse_qs
)
from http.server import (
    ThreadingHTTPServer,
    BaseHTTPRequestHandler
)

import pyrogram

from pyrogram import __version__ as pyrogram_version  # noqa.
from pyrogram.connection.proxy import normalize_proxy
from pyrogram.qrlogin import QRLogin
from pyrogram.errors import (
    FloodWait,
    BadRequest,
    Unauthorized,
    AuthTokenExpired,
    PhoneCodeExpired,
    PhoneCodeInvalid,
    PhoneNumberInvalid,
    SessionPasswordNeeded
)

from trmd import (
    log,
    console,
    TRMD_WEB_SESSIONS,
    VERSION_WITH_COMMIT
)
from trmd.remote import rc
from trmd.language import (
    _,
    lang
)
from trmd.notice import NoticeHub
from trmd.parser import PARSE_ARGS
from trmd.path_tool import split_path
from trmd.storage import (
    StorageType,
    TRMDStorage
)
from trmd.stdio import (
    MetaData,
    PanelTable,
    ConnectionStatus
)
from trmd.task import (
    UploadTask,
    DownloadTask
)
from trmd.utils import (
    ChatInfo,
    is_docker,
    get_local_ip,
    parse_chat_id,
    normalize_msgid,
    get_message_dtype
)
from trmd.enums import (
    Issues,
    WebMeta,
    WebLoginKey,
    UploadStatus,
    DownloadType,
    WebLoginError,
    WebLoginEvent,
    WebLoginPhase,
    WebLoginState,
    WebLoginAction,
    WebLoginMethod,
    DownloadStatus,
    SaveDirectoryPrefix,
    WebConfigSaveResult
)


class WebHandler(BaseHTTPRequestHandler):
    """处理网页面板的请求。"""
    server_version: str = 'TRMDWeb'
    session_cookie_token: str = ''  # 本次响应要下发的会话令牌;为空表示不新签发Cookie。
    session_cookie_remember: bool = False  # 新Cookie是否带30天Max-Age;False为浏览器会话Cookie。
    expire_session: bool = False  # 本次响应是否需要清除Cookie(退出登录)。
    first_login: bool = False  # 本次请求是否属于未携带有效Cookie的首次登录。
    # data-auth 表示已启用密码认证,前端据此显示"退出登录"入口。
    FIRST_LOGIN_BODY: bytes = b'<body data-auth="1" data-first-login="1" data-bot="__HAS_BOT__" data-storage="__HAS_STORAGE__">'  # 首次登录时写入首页的标记,供页面自动展示卡片。
    # 已设置账号密码时注入:首屏先隐藏页面内容,避免F5刷新时闪现一瞬间的已登录界面。
    LOGIN_BODY: bytes = b'<body data-auth="1" class="logged-out" data-bot="__HAS_BOT__" data-storage="__HAS_STORAGE__">'
    VERSION_PLACEHOLDER: bytes = b'__VERSION__'  # 首页模板中的TRMD版本占位符,返回页面时替换为实际版本号。
    # 首页模板中的Pyrogram版本占位符,返回页面时替换为实际版本号。
    PYROGRAM_PLACEHOLDER: bytes = b'__PYROGRAM_VERSION__'
    HAS_BOT_PLACEHOLDER: bytes = b'__HAS_BOT__'  # 是否配置了机器人(bot_token),前端据此隐藏上传与监听侧边栏。
    HAS_STORAGE_PLACEHOLDER: bytes = b'__HAS_STORAGE__'  # 记录数据库是否可用,前端据此展示记录侧边栏。
    CONFIG_LOGIN_BODY: bytes = b'<body class="config-body logged-out">'  # 配置向导未登录时标记前端展示登录卡片。
    # 公共HTML片段占位符 -> partials下的片段文件;所有页面共用唯一来源,避免各页手写重复导致样式分叉。
    PARTIAL_FILES: dict = {
        b'__HEAD_COMMON__': os.path.join('partials', '_head.html'),
        b'__BG_CANVAS__': os.path.join('partials', '_bg.html'),
        b'__COMMON_SCRIPTS__': os.path.join('partials', '_scripts.html'),
        b'__CONFIRM_MODAL__': os.path.join('partials', '_confirm_modal.html')
    }

    def do_GET(self) -> None:  # noqa.
        web: Union[Web, None] = getattr(self.server, 'web', None)
        path: str = urlparse(self.path).path
        if web is not None and path == '/login':
            self.__response_login_entry(web)
            return
        if web is not None and web.config_guide is not None:
            self.__config_do_get(web)
            return
        if urlparse(self.path).path == '/api/telegram/state':
            if self.__check_credential() is False:  # noqa.
                return
            self.__response_telegram_state()
            return
        if urlparse(self.path).path == '/api/config/state':
            if self.__check_credential() is False:  # noqa.
                return
            self.__response_config_state(closed=True)
            return
        if web is not None and path == '/config':
            if self.__has_web_credential():
                self.__response_runtime_config_page(web)
            else:
                self.__redirect_to('/login')
            return
        if web is not None and path == '/api/config/current':
            if self.__check_credential() is False:  # noqa.
                return
            self.__response_config_current(web)
            return
        if web is not None and path == '/api/config/proxy':
            if self.__check_credential() is False:  # noqa.
                return
            self.__response_system_proxy()
            return
        if self.path.startswith('/api/'):
            # 接口需要认证;页面与静态资源放行,否则登录卡片自身无法加载。
            if self.__check_auth() is False:  # noqa.
                return
            if self.path.startswith('/api/progress'):
                self.__response_progress()
            elif self.path.startswith('/api/storage/disk'):
                self.__response_disk_usage()
            elif self.path.startswith('/api/storage'):
                self.__response_storages()
            else:
                self.send_error(404)
            return
        self.__response_static()

    def do_POST(self) -> None:  # noqa.
        web: Union[Web, None] = getattr(self.server, 'web', None)
        if web is not None and web.config_guide is not None:
            self.__config_do_post(web)
            return
        if self.path.startswith('/api/login'):
            self.__response_login()  # 登录接口本身不能被认证拦截。
            return
        if self.path.startswith('/api/logout'):
            self.__response_logout()  # 退出登录校验面板凭据,不要求Telegram已授权。
            return
        if urlparse(self.path).path == '/api/telegram/login':
            self.__response_telegram_login()
            return
        if urlparse(self.path).path == '/api/config/save':
            # 运行中修改配置在Telegram登录期间同样可用,仅校验网页面板凭据。
            if self.__check_credential() is False:  # noqa.
                return
            self.__response_runtime_config_save()
            return
        if self.__check_auth() is False:  # noqa.
            return
        if self.path.startswith('/api/listener/remove'):
            self.__response_remove_listener()
        elif self.path.startswith('/api/pause'):
            self.__response_set_pause()  # 三个历史路径等价:统一入口,多项改动只落盘一次。
        elif self.path.startswith('/api/download/cancel'):
            self.__response_cancel_task()
        elif self.path.startswith('/api/upload/cancel'):
            self.__response_cancel_upload()
        else:
            self.send_error(404)

    @staticmethod
    def replace_body_tag(body: bytes, tag: bytes) -> bytes:
        """替换首页的<body>起始标签,注入认证标记与机器人标记。
        模板的<body>可能携带属性,直接按固定字符串替换会漏掉,故用正则匹配起始标签本身。"""
        return re.sub(WebMeta.BODY_TAG_PATTERN, tag, body, count=1)

    @staticmethod
    def inject_partials(body: bytes, template_directory: str) -> bytes:
        """按页面中实际出现的占位符注入对应公共HTML片段(仅替换用到的片段,未用到的不读取文件)。"""
        for placeholder, relative_path in WebHandler.PARTIAL_FILES.items():
            if placeholder in body:
                with open(file=os.path.join(template_directory, relative_path), mode='rb') as f:
                    body = body.replace(placeholder, f.read())
        return body

    def __config_do_get(self, web: 'Web') -> None:
        """处理配置向导模式的GET请求,复用主面板的认证、静态资源与翻译机制。"""
        path: str = urlparse(self.path).path
        if path in ('/', '/config'):
            if self.__has_web_credential():
                self.__response_config_page(web)
            else:
                self.__redirect_to('/login')
            return
        if path == '/api/config/state':
            if self.__check_credential() is False:  # noqa.
                return
            self.__response_config_state(closed=False)
            return
        if path == '/api/config/proxy':
            if self.__check_auth() is False:  # noqa.
                return
            self.__response_system_proxy()
            return
        self.__response_static()

    def __config_do_post(self, web: 'Web') -> None:
        """处理配置向导模式的POST请求,复用主面板的登录与认证机制。"""
        path: str = urlparse(self.path).path
        if path == '/api/login':
            self.__response_login()  # 登录接口本身不能被认证拦截。
            return
        if path == '/api/logout':
            self.__response_logout()  # 与面板模式一致:凭据校验在__response_logout内部完成。
            return
        if self.__check_auth() is False:  # noqa.
            return
        payload: dict = self.__read_json()
        if path == '/api/config/save':
            guide = web.config_guide
            if guide is None:
                self.__response_config_submit(status=False, e_code=_('Config file saved.'), http_status=409)
                return
            config, errors = guide.validate(payload)
            if errors:
                self.__response_config_submit(status=False, errors=errors)
                return
            result: str = guide.save(config)
            if result == WebConfigSaveResult.CLOSED:
                self.__response_config_submit(status=False, e_code=_('Config file saved.'), http_status=409)
                return
            if result == WebConfigSaveResult.FAILED:
                self.__response_config_submit(status=False, e_code=_('Config file save failed, please retry later.'))
                return
            self.__response_config_submit(status=True)
            return
        self.send_error(404)

    def __response_config_state(self, closed: bool) -> None:
        """返回配置向导状态:closed为True表示已由其他端提交或已结束。"""
        self.__response_body(
            body=json.dumps({'closed': closed}, ensure_ascii=False).encode('UTF-8'),
            content_type='application/json; charset=utf-8'
        )

    def __response_config_submit(
            self, status: bool,
            errors: Union[dict, None] = None,
            e_code: str = '',
            http_status: int = 200
    ) -> None:
        """统一/api/config/save的返回结构,所有分支都包含status、errors、e_code。"""
        self.__response_body(
            body=json.dumps({
                'status': status,
                'errors': errors or {},
                'e_code': e_code
            }, ensure_ascii=False).encode('UTF-8'),
            content_type='application/json; charset=utf-8',
            status=http_status
        )

    def __response_config_page(self, web: 'Web') -> None:
        """返回注入了配置预填数据的向导首页,未认证时标记前端展示登录卡片。"""
        with open(file=os.path.join(web.template_directory, WebMeta.CONFIG_FILE), mode='rb') as f:
            body: bytes = f.read()
        authed: bool = self.__has_web_credential()
        if not authed:
            body = WebHandler.replace_body_tag(body, WebHandler.CONFIG_LOGIN_BODY)
        data: dict = {} if not authed else {
            'config': web.config_guide.initial,
            'download_types': list(DownloadType()),
            'prefixes': list(SaveDirectoryPrefix()),
            'defaults': {
                'save_directory': os.path.join(os.getcwd(), 'downloads'),
                'links': os.path.join(os.getcwd(), 'links.txt'),
                'session_directory': web.config_guide.user_config.WORK_DIRECTORY,
                'temp_directory': web.config_guide.user_config.TEMP_DIRECTORY
            },
            'proxy': web.config_guide.get_system_proxy()
        }
        payload: str = json.dumps(data, ensure_ascii=False).replace('<', '\\u003c')
        body = body.replace(b'__CONFIG_DATA__', payload.encode('UTF-8'))
        body = body.replace(b'__I18N_LANG__', lang.language.encode('UTF-8'))
        body = WebHandler.inject_partials(body, web.template_directory)
        self.__response_body(body=body, content_type='text/html; charset=utf-8')

    def __response_runtime_config_page(self, web: 'Web') -> None:
        """返回运行中完整配置页:复用config.html并注入当前配置与runtime标记,提示重启生效。"""
        from trmd.config import WebConfig  # 局部导入避免与trmd.config的顶层Web导入循环。
        with open(file=os.path.join(web.template_directory, WebMeta.CONFIG_FILE), mode='rb') as f:
            body: bytes = f.read()
        user_config = web.downloader.app.user_config
        data: dict = {
            'config': copy.deepcopy(user_config.config),
            'download_types': list(DownloadType()),
            'prefixes': list(SaveDirectoryPrefix()),
            'defaults': {
                'save_directory': os.path.join(os.getcwd(), 'downloads'),
                'links': os.path.join(os.getcwd(), 'links.txt'),
                'session_directory': user_config.WORK_DIRECTORY,
                'temp_directory': user_config.TEMP_DIRECTORY
            },
            'proxy': WebConfig.get_system_proxy(),
            'runtime': True
        }
        payload: str = json.dumps(data, ensure_ascii=False).replace('<', '\\u003c')
        body = body.replace(b'__CONFIG_DATA__', payload.encode('UTF-8'))
        body = body.replace(b'__I18N_LANG__', lang.language.encode('UTF-8'))
        body = WebHandler.inject_partials(body, web.template_directory)
        self.__response_body(body=body, content_type='text/html; charset=utf-8')

    def __response_config_current(self, web: 'Web') -> None:
        """返回运行中当前全量配置,供完整配置页提交前比对后台是否被别处修改。"""
        self.__response_body(
            body=json.dumps(
                {'status': True, 'config': copy.deepcopy(web.downloader.app.user_config.config)},
                ensure_ascii=False
            ).encode('UTF-8'),
            content_type='application/json; charset=utf-8'
        )

    def __response_system_proxy(self) -> None:
        """返回当前系统代理设置,无系统代理时返回enable_proxy为False的空结构。"""
        from trmd.config import WebConfig  # 局部导入避免与trmd.config的顶层Web导入循环。
        proxy = WebConfig.get_system_proxy()
        body: dict = proxy if proxy else {
            'enable_proxy': False,
            'scheme': None,
            'hostname': None,
            'port': None,
            'username': None,
            'password': None
        }
        self.__response_body(
            body=json.dumps(body, ensure_ascii=False).encode('UTF-8'),
            content_type='application/json; charset=utf-8'
        )

    def __response_runtime_config_save(self) -> None:
        """运行中完整配置保存:复用WebConfig.validate校验并原子落盘,不触发向导finish;实时项热应用,其余重启生效。"""
        from trmd.config import WebConfig  # 局部导入避免与trmd.config的顶层Web导入循环。
        web: Union[Web, None] = getattr(self.server, 'web', None)
        if web is None or web.downloader is None or web.downloader.app is None:
            self.__response_config_submit(status=False, e_code=_('Config not loaded, cannot modify.'))
            return
        user_config = web.downloader.app.user_config
        guide = WebConfig(user_config, copy.deepcopy(user_config.config))
        config, errors = guide.validate(self.__read_json())
        if errors:
            self.__response_config_submit(status=False, errors=errors)
            return
        if not user_config.save_config(config):
            self.__response_config_submit(status=False, e_code=_('Config file save failed, please retry later.'))
            return
        user_config.config = copy.deepcopy(config)
        web.apply_runtime_fields(config)
        self.__response_config_submit(status=True)

    def log_message(self, fmt, *args) -> None:
        """屏蔽默认的请求日志,避免污染终端输出。"""

    def __has_web_credential(self) -> bool:
        """仅判断当前请求是否持有有效面板凭据(会话Cookie或Basic),不发送响应。"""
        web: Union[Web, None] = getattr(self.server, 'web', None)
        if web is None or not web.username:
            return True
        if web.check_session(self.__get_cookie()):
            return True
        authorization: str = self.headers.get('Authorization', '')
        if not authorization.startswith('Basic '):
            return False
        try:
            credential: str = base64.b64decode(authorization.split(' ', 1)[1]).decode('UTF-8')
        except Exception:  # noqa.
            return False
        return credential == f'{web.username}:{web.password}'

    def __issue_session_cookie(self, remember: bool) -> str:
        """签发新会话令牌并准备随响应下发对应Cookie。"""
        web: Union[Web, None] = getattr(self.server, 'web', None)
        token: str = web.create_session(remember) if web is not None else ''
        self.session_cookie_token = token
        self.session_cookie_remember = remember
        self.expire_session = False
        return token

    def __check_credential(self) -> bool:
        """校验网页面板账号凭据(会话Cookie或Basic认证),不要求Telegram已授权。"""
        self.session_cookie_token = ''
        self.session_cookie_remember = False
        self.first_login = False
        if not self.__has_web_credential():
            self.__response_unauthorized()
            return False
        web: Union[Web, None] = getattr(self.server, 'web', None)
        # Basic请求首次校验通过时同样签发会话Cookie,保证后续浏览器导航请求自带凭据。
        if web is not None and web.username and not web.check_session(self.__get_cookie()):
            if self.headers.get('Authorization', '').startswith('Basic '):
                self.__issue_session_cookie(remember=False)
                self.first_login = True
        return True

    def __check_auth(self) -> bool:
        """校验认证:必须先完成Telegram授权,再校验会话Cookie或Basic认证。"""
        self.session_cookie_token = ''
        self.session_cookie_remember = False
        self.first_login = False
        web: Union[Web, None] = getattr(self.server, 'web', None)
        if web is not None and web.state is not None and not web.state.authorized:
            self.__response_unauthorized()  # Telegram未授权时拒绝一切面板数据接口与一键登录链接。
            return False
        return self.__check_credential()

    def __get_cookie(self) -> str:
        """读取请求头中指定名称的Cookie。"""
        for item in self.headers.get('Cookie', '').split(';'):
            name, i, value = item.strip().partition('=')
            if name == WebMeta.COOKIE_NAME:
                return value
        return ''

    def __response_unauthorized(self) -> None:
        """返回需要认证的响应。
        不下发 WWW-Authenticate:否则浏览器会弹出系统自带的账号密码框,
        无法套用页面风格;改由前端展示毛玻璃登录卡片。"""
        self.send_response(401)
        self.send_header('Content-Length', '0')
        self.end_headers()

    def __response_login(self) -> None:
        """校验登录卡片提交的账号密码。
        成功后统一下发会话Cookie:勾选"30天内免登录"带30天Max-Age并持久化,未勾选则为浏览器会话Cookie。
        Cookie随页面跳转与刷新自动携带,保证服务端始终能直接渲染已认证的页面。"""
        self.session_cookie_token = ''
        self.session_cookie_remember = False
        self.expire_session = False
        web: Union[Web, None] = getattr(self.server, 'web', None)
        payload: dict = self.__read_json()
        ok: bool = False
        if web is not None:
            if not web.username:  # 未设置账号密码时直接放行。
                ok = True
            else:
                username: str = str(payload.get('username') or '')
                password: str = str(payload.get('password') or '')
                ok = username == web.username and password == web.password
        session_token: str = ''
        if ok:
            session_token = self.__issue_session_cookie(remember=bool(payload.get('remember')))
            self.first_login = bool(web and web.username)
        self.__response_body(
            body=json.dumps(
                {
                    'status': ok,
                    'first_login': bool(ok and web and web.username),
                    'telegram_authorized': bool(web and web.state is not None and web.state.authorized),
                    'config_guide': bool(web and web.config_guide is not None),
                    'token': session_token
                },
                ensure_ascii=False
            ).encode('UTF-8'),
            content_type='application/json; charset=utf-8',
            status=200 if ok else 401
        )

    def __response_telegram_state(self) -> None:
        """返回Telegram登录状态快照(需面板账号凭据),供Telegram登录覆盖层轮询。"""
        web: Union[Web, None] = getattr(self.server, 'web', None)
        login: Union[Web, None] = web if web and web.state is not None else None
        state: dict = login.login_snapshot() if login else {WebLoginKey.PHASE: WebLoginPhase.CHECKING}
        if login is not None and state.get(WebLoginKey.PHASE) == WebLoginPhase.CONNECTED and not login.state.granted:
            # Telegram已授权但面板会话已退出:告知前端改走账号密码登录,避免卡在checking。
            state = {
                WebLoginKey.PHASE: WebLoginPhase.CHECKING,
                WebLoginKey.PASSWORD_REQUIRED: True
            }
        self.__response_body(
            body=json.dumps(state, ensure_ascii=False).encode('UTF-8'),
            content_type='application/json; charset=utf-8'
        )

    def __response_telegram_login(self) -> None:
        """处理Telegram登录动作(需已通过网页面板凭据,会话Cookie在面板认证时已下发)。"""
        if self.__check_credential() is False:  # noqa.
            return
        web: Union[Web, None] = getattr(self.server, 'web', None)
        try:
            if web is None or web.state is None:
                raise LoginError(WebLoginError.NOT_READY, 503)
            state: dict = web.dispatch(self.__read_json())
        except LoginError as e:
            log.warning(_('Telegram login request failed due to "{error}"').format(error=e.code))
            self.__response_body(
                body=json.dumps({'status': False, 'error': e.code}, ensure_ascii=False).encode('UTF-8'),
                content_type='application/json; charset=utf-8',
                status=e.status
            )
            return
        except Exception as e:  # noqa: BLE001.
            log.debug(_('Telegram login request failed due to "{error}"').format(error=e))
            self.__response_body(
                body=json.dumps({'status': False, 'error': WebLoginError.LOGIN_FAILED}, ensure_ascii=False).encode(
                    'UTF-8'),
                content_type='application/json; charset=utf-8',
                status=500
            )
            return
        self.__response_body(
            body=json.dumps({'status': True, 'state': state}, ensure_ascii=False).encode('UTF-8'),
            content_type='application/json; charset=utf-8'
        )

    def __redirect_to(self, location: str) -> None:
        """返回302跳转并附带本次响应需要下发的Cookie。"""
        self.send_response(302)
        self.send_header('Location', location)
        self.send_header('Content-Length', '0')
        self.__response_session_cookie()
        self.end_headers()

    def __response_login_entry(self, web: 'Web') -> None:
        """处理登录入口:带token走免密链接;已登录跳首页;未登录渲染独立的login.html。"""
        query: dict = parse_qs(urlparse(self.path).query)
        if 'token' in query:
            self.__response_login_link()
            return
        if self.__has_web_credential():
            self.__redirect_to('/')
            return
        self.__response_login_page(web)

    def __response_login_page(self, web: 'Web') -> None:
        """返回独立的网页面板账号密码登录页。"""
        with open(file=os.path.join(web.template_directory, WebMeta.LOGIN_FILE), mode='rb') as f:
            body: bytes = f.read()
        body = body.replace(b'__I18N_LANG__', lang.language.encode('UTF-8'))
        body = WebHandler.inject_partials(body, web.template_directory)
        self.__response_body(body=body, content_type='text/html; charset=utf-8')

    def __response_login_link(self) -> None:
        """处理一键登录链接:令牌有效则签发30天会话Cookie跳首页,无效则跳登录页。"""
        web: Union[Web, None] = getattr(self.server, 'web', None)
        query: dict = parse_qs(urlparse(self.path).query)
        token: str = (query.get('token') or [''])[0]
        valid: bool = bool(web is not None and token and token == web.token)
        if valid:
            self.__issue_session_cookie(remember=True)  # 有效令牌签发独立的30天会话Cookie,不直接暴露主令牌。
        self.__redirect_to('/' if valid else '/login')

    def __response_session_cookie(self) -> None:
        """下发或清除Cookie。
        勾选"30天内免登录"时下发带Max-Age的长期Cookie;未勾选下发会话Cookie;退出登录下发Max-Age=0清除Cookie。"""
        if self.session_cookie_token:
            max_age: str = (
                f'Max-Age={WebMeta.REMEMBER_COOKIE_MAX_AGE}; '
                if self.session_cookie_remember else ''
            )
            cookie: str = (
                f'{WebMeta.COOKIE_NAME}={self.session_cookie_token}; '
                f'{max_age}Path=/; HttpOnly; SameSite=Lax'
            )
        elif self.expire_session:
            # Max-Age=0 让浏览器立即丢弃该Cookie(HttpOnly 无法由前端 JS 删除)。
            cookie = f'{WebMeta.COOKIE_NAME}=; Max-Age=0; Path=/; HttpOnly; SameSite=Lax'
        else:
            return
        self.send_header('Set-Cookie', cookie)

    def __response_logout(self) -> None:
        """退出当前会话:注销本端会话令牌并清除本浏览器Cookie,不影响其他设备已登录的会话。"""
        if self.__check_credential() is False:  # noqa.
            return
        web: Union[Web, None] = getattr(self.server, 'web', None)
        if web is not None:
            tokens: tuple = (self.__get_cookie(), self.session_cookie_token)
            for token in tokens:
                web.drop_session(token)
        self.session_cookie_token = ''
        self.session_cookie_remember = False
        self.expire_session = True
        self.__response_body(
            body=json.dumps({'status': True}, ensure_ascii=False).encode('UTF-8'),
            content_type='application/json; charset=utf-8'
        )

    def __response_body(self, body: bytes, content_type: str, status: int = 200,
                        cache_control: str = 'no-store', etag: str = '') -> None:
        """返回指定内容的响应,status 用于登录失败时返回401或ETag命中时返回304。"""
        self.send_response(status)
        if status != 304:
            self.send_header('Content-Type', content_type)
            self.send_header('Content-Length', str(len(body)))
        self.send_header('Cache-Control', cache_control)
        if etag:
            self.send_header('ETag', etag)
        self.__response_session_cookie()
        try:
            self.end_headers()
            if status != 304:
                self.wfile.write(body)
        except (ConnectionAbortedError, ConnectionResetError, BrokenPipeError) as e:
            log.info(_('Response write aborted by client due to "{error}"').format(error=e))

    def __response_progress(self) -> None:
        """返回进度数据的JSON。"""
        web: Union[Web, None] = getattr(self.server, 'web', None)
        query: dict = parse_qs(urlparse(self.path).query)
        section: str = (query.get('section') or [''])[0]
        data: dict = web.snapshot(section=section) if web else {}
        self.__response_body(
            body=json.dumps(data, ensure_ascii=False).encode('UTF-8'),
            content_type='application/json; charset=utf-8'
        )

    def __response_storages(self) -> None:
        """返回网页下载/上传存储的JSON,读取时实时校验文件是否存在,不存在的条目直接丢弃。

        返回该类型的全部记录;分页与按频道分组由前端完成。
        """
        web: Union[Web, None] = getattr(self.server, 'web', None)
        query: dict = parse_qs(urlparse(self.path).query)
        storage_type: str = (query.get('type') or [''])[0]
        storages: list = web.get_storage(storage_type=storage_type) if web else []
        self.__response_body(
            body=json.dumps({'storage': storages}, ensure_ascii=False).encode('UTF-8'),
            content_type='application/json; charset=utf-8'
        )

    def __response_disk_usage(self) -> None:
        """返回下载保存目录所在磁盘空间信息的JSON。"""
        web: Union[Web, None] = getattr(self.server, 'web', None)
        data: dict = web.disk_usage() if web else {}
        self.__response_body(
            body=json.dumps(data, ensure_ascii=False).encode('UTF-8'),
            content_type='application/json; charset=utf-8'
        )

    def __read_json(self) -> dict:
        """读取请求体中的JSON数据,解析失败时返回空字典。"""
        try:
            length: int = int(self.headers.get('Content-Length') or 0)
        except (TypeError, ValueError):
            return {}
        if length <= 0:
            return {}
        try:
            return json.loads(self.rfile.read(length).decode('UTF-8'))
        except Exception as e:
            log.debug(_('Failed to parse request data due to "{error}"').format(error=e))
            return {}

    def __response_remove_listener(self) -> None:
        """处理移除监听下载与监听转发的请求。"""
        web: Union[Web, None] = getattr(self.server, 'web', None)
        payload: dict = self.__read_json()
        if web is None:
            body: dict = {'status': False, 'e_code': _('Web panel not ready.')}
        else:
            body: dict = web.remove_listener(
                kind=str(payload.get('kind') or ''),
                link=str(payload.get('link') or '')
            )
        self.__response_body(
            body=json.dumps(body, ensure_ascii=False).encode('UTF-8'),
            content_type='application/json; charset=utf-8'
        )

    def __response_set_pause(self) -> None:
        """处理全局暂停/恢复的请求。"""
        web: Union[Web, None] = getattr(self.server, 'web', None)
        payload: dict = self.__read_json()
        if web is None:
            body: dict = {'status': False, 'e_code': _('Web panel not ready.')}
        else:
            body: dict = web.set_pause(bool(payload.get('paused')))
        self.__response_body(
            body=json.dumps(body, ensure_ascii=False).encode('UTF-8'),
            content_type='application/json; charset=utf-8'
        )

    def __response_cancel_task(self) -> None:
        """处理取消下载任务的请求。"""
        web: Union[Web, None] = getattr(self.server, 'web', None)
        payload: dict = self.__read_json()
        if web is None:
            body: dict = {'status': False, 'e_code': _('Web panel not ready.')}
        else:
            body: dict = web.cancel_task(
                link=payload.get('link'),
                message_id=payload.get('message_id'),
                chat_id=payload.get('chat_id')
            )
        self.__response_body(
            body=json.dumps(body, ensure_ascii=False).encode('UTF-8'),
            content_type='application/json; charset=utf-8'
        )

    def __response_cancel_upload(self) -> None:
        """处理取消上传任务的请求。"""
        web: Union[Web, None] = getattr(self.server, 'web', None)
        payload: dict = self.__read_json()
        if web is None:
            body: dict = {'status': False, 'e_code': _('Web panel not ready.')}
        else:
            body: dict = web.cancel_upload_task(
                chat_id=payload.get('chat_id'),
                file_path=payload.get('file_path')
            )
        self.__response_body(
            body=json.dumps(body, ensure_ascii=False).encode('UTF-8'),
            content_type='application/json; charset=utf-8'
        )

    def __response_static(self) -> None:
        """返回网页模板与静态目录下的文件。"""
        web: Union[Web, None] = getattr(self.server, 'web', None)
        if web is None:
            self.send_error(404)
            return
        name: str = unquote(self.path.split('?')[0].lstrip('/'))
        if not name:  # 根路径返回首页,其余请求一律按静态资源处理。
            root: str = os.path.abspath(web.template_directory)
            file_path: str = os.path.join(root, WebMeta.INDEX_FILE)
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
            if not self.__has_web_credential():
                self.__redirect_to('/login')
                return
            tg_authorized = bool(web and web.state and web.state.authorized)
            if self.first_login and tg_authorized:
                page = WebHandler.replace_body_tag(page, WebHandler.FIRST_LOGIN_BODY)
            elif web and not tg_authorized:
                # 账号认证通过但Telegram尚未授权:进入Telegram登录覆盖层。
                page = WebHandler.replace_body_tag(page, WebHandler.LOGIN_BODY)
            page = page.replace(
                WebHandler.VERSION_PLACEHOLDER,
                f'{VERSION_WITH_COMMIT}'.encode('UTF-8')
            )
            page = page.replace(
                WebHandler.PYROGRAM_PLACEHOLDER,
                f'{pyrogram_version}'.encode('UTF-8')
            )
            page = page.replace(  # 注入是否配置机器人,前端据此隐藏上传与监听侧边栏。
                WebHandler.HAS_BOT_PLACEHOLDER,
                b'1' if (web and web.has_bot) else b'0'
            )
            page = page.replace(  # 注入记录数据库是否可用,前端据此展示记录侧边栏。
                WebHandler.HAS_STORAGE_PLACEHOLDER,
                b'1' if (web and web.has_storage) else b'0'
            )
            page = page.replace(b'__I18N_LANG__', lang.language.encode('UTF-8'))
            page = WebHandler.inject_partials(page, web.template_directory)
            body = page
        content_type: str = mimetypes.guess_type(file_path)[0] or 'application/octet-stream'
        if content_type.startswith('text/'):
            content_type: str = f'{content_type}; charset=utf-8'
        # 前端 i18next 语言包走 HTTP 条件缓存:no-cache 要求每次验证,ETag 取内容摘要,
        # 命中 If-None-Match 返回 304,译文更新后浏览器立即拿到新内容,无需等 localStorage 过期。
        if name.startswith('locales/') and name.endswith('.json'):
            etag: str = '"{}"'.format(hashlib.sha1(body).hexdigest())
            if self.headers.get('If-None-Match') == etag:
                self.__response_body(body=b'', content_type=content_type, status=304,
                                     cache_control='no-cache', etag=etag)
                return
            self.__response_body(body=body, content_type=content_type,
                                 cache_control='no-cache', etag=etag)
            return
        self.__response_body(body=body, content_type=content_type)


class LoginError(Exception):
    """登录接口返回给前端的业务错误。"""

    def __init__(self, code: str, status: int = 400):
        self.code = code
        self.status = status
        super().__init__(code)


class WebSession:
    EPHEMERAL_SESSION: dict = {}  # 非持久会话令牌->0,仅驻留内存不写盘,与持久会话分开管理。

    @staticmethod
    def gen_random_credential() -> dict:
        return {
            'username': WebSession.gen_random_token(8),
            'password': WebSession.gen_random_token(12)
        }

    @staticmethod
    def gen_random_token(length: int = 32) -> str:
        """生成指定长度的随机令牌。"""
        chars: str = string.ascii_letters + string.digits
        return ''.join(random.choices(chars, k=length))

    @staticmethod
    def reset_web_session() -> str:
        """重新生成并持久化网页面板主令牌,同时清空持久化的会话列表。"""
        token: str = WebSession.gen_random_token()
        WebSession.save_web_session({}, token)
        return token

    @staticmethod
    def save_web_session(
            sessions: dict,
            token: str,
            max_sessions: int = WebMeta.MAX_SESSIONS,
            persist: bool = True
    ) -> None:
        """按上限截断会话(原地修改sessions);persist为True时原子写回TRMD_WEB_SESSIONS文件。"""
        while len(sessions) > max_sessions:  # 按插入顺序原地淘汰最早会话。
            sessions.pop(next(iter(sessions)), None)
        if not token or not persist:
            return
        now: float = time.time()
        persistent: dict = {
            item: float(exp)
            for item, exp in sessions.items()
            if isinstance(item, str) and item and exp and float(exp) > now
        }
        temp_path: str = f'{TRMD_WEB_SESSIONS}.temp'
        try:
            with open(file=temp_path, mode='w', encoding='UTF-8') as f:
                json.dump({'token': token, 'sessions': persistent}, f)
            os.replace(temp_path, TRMD_WEB_SESSIONS)
        except OSError as e:
            log.warning(_('Failed to save the web panel token due to "{error}"').format(error=e))
            try:
                if os.path.isfile(temp_path):
                    os.remove(temp_path)
            except OSError:
                pass

    @staticmethod
    def check_web_session() -> dict:
        """校验TRMD_WEB_SESSIONS中的{token,sessions}结构;不存在或格式无效时返回空字典。"""
        try:
            with open(file=TRMD_WEB_SESSIONS, mode='r', encoding='UTF-8') as f:
                data = json.load(f)
        except (OSError, ValueError):
            return {}
        if (not isinstance(data, dict) or not isinstance(data.get('token'), str)
                or not isinstance(data.get('sessions'), dict)):
            return {}
        return data

    @staticmethod
    def load_web_session() -> tuple:
        """读取主令牌与有效的30天免登录会话(只读一次盘);主令牌不存在时生成并清空持久化会话。
        超过MAX_SESSIONS时按插入顺序裁掉最早会话并同步落盘,避免文件被塞入超限会话后绕过上限。"""
        data: dict = WebSession.check_web_session()
        token: str = data.get('token', '')
        if not token:
            log.info(_('Web panel token generated: "{token}".').format(token=TRMD_WEB_SESSIONS))
            return WebSession.reset_web_session(), {}
        now: float = time.time()
        sessions: dict = {
            item: float(exp)
            for item, exp in data['sessions'].items()
            if isinstance(item, str) and item and isinstance(exp, (int, float)) and float(exp) > now
        }
        if len(sessions) > WebMeta.MAX_SESSIONS:  # 超限时由save_web_session统一截断并落盘,未超限不写盘。
            WebSession.save_web_session(sessions, token)
        return token, sessions


class Web:
    # 网页面板资源的目录约定。
    # templates:存放HTML页面,新增页面时需在此登记模板名称以便路由。
    # static:存放静态资源,按类型分子目录(css、js、img、fonts、vendor),
    # 页面里用相对于站点根的路径引用,如"css/style.css"。
    TEMPLATE_DIRECTORY: str = 'templates'
    STATIC_DIRECTORY: str = 'static'
    UNGROUPED: str = _('Ungrouped')
    REMOVE_LISTEN_TIMEOUT: int = 10  # 等待事件循环移除监听的超时时间,单位为秒。
    STORAGE_TIMEOUT: int = 3  # 等待事件循环返回网页记录的超时时间,单位为秒。
    LOGIN_START_TIMEOUT: int = 30  # 启动登录(connect/send_code)的硬超时,防止网络半开导致starting永久卡住。
    UNAVAILABLE_RETRY_INTERVAL: int = 5  # 处于unavailable时自动重连校验本地session的间隔,实现来网自愈。
    QR_WAIT_TIMEOUT: int = 120  # 单次等待扫码/换码的硬超时,防止底层网络await无超时卡死状态机。
    QR_STOP_TIMEOUT: int = 3  # 取消扫码时等待qr_task退出的超时。
    CACHE_SIZE_INTERVAL: int = 30  # 缓存目录大小的最短重算间隔,单位为秒:全盘遍历开销大,不能跟着3秒轮询跑。
    UNFINISHED_STATE: tuple = (
        DownloadStatus.PENDING,
        DownloadStatus.DOWNLOADING
    )  # 尚未出结果的消息状态。
    LOCAL_IP: str = get_local_ip()

    def __init__(self, downloader, config_guide=None):
        self.downloader = downloader  # 下载器实例,用于读取app,进度条与监听信息。
        self.config_guide = config_guide  # 配置向导业务对象,非None表示当前服务处于配置向导模式。
        self.cache_size_stamp: float = 0.0  # 上次统计缓存目录大小的时刻,用于节流。
        self.cache_size_value: int = 0  # 上次统计出的缓存目录字节数。
        self.filled_chat_ids: set = set()  # 已补全过标题的频道ID,避免重复扫描与重复回写。
        # 是否配置了机器人,决定前端是否展示上传与监听侧边栏(无机器人时只有下载可用)。
        self.has_bot = bool(downloader and getattr(downloader.app.user_config, 'bot_token', None))
        self.credential: dict = WebSession.gen_random_credential()
        self.port: int = self.get_free_port(PARSE_ARGS.port)
        self.username: str = self.credential.get(WebMeta.USERNAME)
        self.password: str = self.credential.get(WebMeta.PASSWORD)
        self.token, self.sessions = WebSession.load_web_session()  # 免密主令牌与已签发会话令牌->过期时间(只读一次盘)。
        self.session_lock: threading.Lock = threading.Lock()
        self.template_directory, self.static_directory = self.get_web_directory()
        self.server: Union[ThreadingHTTPServer, None] = None
        self.thread: Union[threading.Thread, None] = None
        self.state: Union[WebLoginState, None] = None
        self.client: Union[pyrogram.Client, None] = None
        self.loop: Union[AbstractEventLoop, None] = None
        self.inputs: asyncio.Queue = asyncio.Queue()
        self.login_task: Union[asyncio.Task, None] = None
        if downloader:
            self.init_login(downloader)

    @property
    def has_storage(self) -> bool:
        """记录数据库是否可用,决定前端是否展示记录入口。

        数据库在主流程启动后打开且可能失败回退为None,故不能像has_bot那样在初始化时确定,必须实时判断。
        """
        return bool(getattr(self.downloader, 'storage_database', None))

    @staticmethod
    def __bind_port(port: int) -> int:
        """绑定指定端口,返回实际占用的端口。"""
        # 不设置SO_REUSEADDR,否则Windows下会绑到已被占用的端口,导致连接被其它进程接管。
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            s.bind(('', port))
            return s.getsockname()[1]

    @staticmethod
    def get_free_port(port: int) -> int:
        """获取可用端口,指定端口被占用时自动分配。"""
        try:
            return Web.__bind_port(port)
        except OSError as e:
            log.warning(
                _('Unable to use port {port}, a new port was automatically assigned due to "{error}"').format(
                    port=port,
                    error=e
                ))
            return Web.__bind_port(0)

    @staticmethod
    def get_web_directory() -> tuple:
        """获取网页模板目录与静态资源目录,打包环境下资源与模块同级。"""
        package_directory: str = os.path.dirname(os.path.abspath(__file__))
        template_directory: str = os.path.join(package_directory, Web.TEMPLATE_DIRECTORY)
        static_directory: str = os.path.join(package_directory, Web.STATIC_DIRECTORY)
        log.info(_('Web template directory: "{template_dir}", static resource directory: "{static_dir}".').format(
            template_dir=template_directory,
            static_dir=static_directory
        ))
        return template_directory, static_directory

    @staticmethod
    def format_seconds(seconds: Union[int, float, None]) -> str:
        """将秒数格式化为易于阅读的剩余时间。"""
        if seconds is None:
            return ''
        seconds: int = int(seconds)
        if seconds < 60:
            return _('{seconds}s').format(seconds=seconds)
        if seconds < 3600:
            return _('{minutes}m{seconds}s').format(minutes=seconds // 60, seconds=seconds % 60)
        return _('{hours}h{minutes}m{seconds}s').format(
            hours=seconds // 3600,
            minutes=seconds % 3600 // 60,
            seconds=seconds % 60
        )

    def start(self) -> bool:
        """在后台线程启动网页面板。"""
        if self.server is not None:
            return True  # 已启动时保持幂等,避免重复创建服务与登录状态机。
        for directory in (self.template_directory, self.static_directory):
            if not os.path.isdir(directory):
                log.error(_('Web panel failed to start, web directory not found: "{directory}".').format(
                    directory=directory
                ))
                return False
        try:
            self.server = ThreadingHTTPServer((WebMeta.BIND_IP, self.port), WebHandler)  # type: ignore[arg-type]
        except OSError as e:
            log.error(_('Web panel failed to start due to "{error}"').format(error=e))
            return False
        self.server.web = self
        # 请求处理线程设为守护线程,退出时不会被网页面板的长连接/在途请求阻塞。
        self.server.daemon_threads = True
        self.thread = threading.Thread(target=self.server.serve_forever, name='TRMDWeb', daemon=True)
        self.thread.start()
        if self.state is not None:
            self.start_login()
        log.info(_('Web panel started, link: "{protocol}://{ip}:{port}".').format(
            protocol=WebMeta.PROTOCOL,
            ip=self.LOCAL_IP,
            port=self.port
        ))
        self.print_meta()
        console.log(Issues.DOCKER_HOST_IP_TIP, style='#5AC8FA') if is_docker() else None
        return True

    def stop(self) -> None:
        """停止网页面板。"""
        if self.state is not None:
            self.close_login()
        srv = self.server
        if srv is None:
            return
        self.server = None
        # 在守护线程中关闭serve_forever:避免仍有长连接/在途请求时shutdown()的
        # __is_shut_down.wait()永久阻塞,导致键盘中断后程序假死、需多次Ctrl+C才退出。
        shutdown_thread = threading.Thread(target=srv.shutdown, daemon=True)
        shutdown_thread.start()
        shutdown_thread.join(timeout=3)
        try:
            srv.server_close()
        except Exception as e:  # noqa: BLE001.
            log.debug(_('Failed to close the web panel listening socket due to "{error}"').format(
                error=e
            ))
        log.info(_('Web panel stopped.'))

    def print_meta(self) -> None:
        """打印网页面板的访问信息。"""
        PanelTable(
            title=_('Web configuration'),
            header=(_('Attribute'), _('Content')),
            data=[
                [_('Port'), self.port],
                [_('Username'), self.username],
                [_('Password'), self.password],
                [_('Link'), f'{WebMeta.PROTOCOL}://{Web.LOCAL_IP}:{self.port}'],
                [_('Passwordless login link'),
                 f'{WebMeta.PROTOCOL}://{Web.LOCAL_IP}:{self.port}/login?token={self.token}']
            ],
            show_lines=True
        ).print_meta()

    def create_session(self, remember: bool = False) -> str:
        """签发独立的浏览器会话令牌;remember为True时持久化30天并受上限约束,否则仅驻留内存不写盘。"""
        token: str = secrets.token_hex(32)
        with self.session_lock:
            self.prune_sessions()
            if remember:
                self.sessions[token] = time.time() + WebMeta.REMEMBER_COOKIE_MAX_AGE
                WebSession.save_web_session(self.sessions, self.token)  # 上限截断并落盘。
            else:
                WebSession.EPHEMERAL_SESSION[token] = 0.0
                WebSession.save_web_session(WebSession.EPHEMERAL_SESSION, '', persist=False)  # 仅按上限截断内存,不写盘。
        return token

    def prune_sessions(self) -> None:
        """清理已过期的持久会话项(调用方需持有session_lock)。"""
        now: float = time.time()
        for token, exp in list(self.sessions.items()):
            if exp and exp <= now:
                self.sessions.pop(token, None)

    def check_session(self, token: str) -> bool:
        """仅校验独立签发的会话令牌是否有效;主令牌不能直接当作会话Cookie使用。"""
        if not token:
            return False
        with self.session_lock:
            exp: float = self.sessions.get(token, -1.0)
            if exp < 0:
                return token in WebSession.EPHEMERAL_SESSION
            if exp and exp <= time.time():
                self.sessions.pop(token, None)
                return False
            return True

    def drop_session(self, token: str) -> None:
        """注销指定的浏览器会话令牌,不影响其他设备会话和免密主令牌。"""
        if not token:
            return
        with self.session_lock:
            if self.sessions.pop(token, None) is not None:
                WebSession.save_web_session(self.sessions, self.token)
            WebSession.EPHEMERAL_SESSION.pop(token, None)

    def logout(self) -> None:
        """退出全部会话:重置免密主令牌并清空所有已签发的浏览器会话。"""
        self.token = WebSession.reset_web_session()
        with self.session_lock:
            self.sessions.clear()
            WebSession.EPHEMERAL_SESSION.clear()

    @staticmethod
    def get_outer_links() -> dict:
        """读取顶栏与菜单使用的外部链接,远程配置缺失时回退到内置默认值。"""
        config: dict = rc.cached_config()
        return {
            'github': config.get('github', rc.DEFAULT_GITHUB) + '/releases',
            'subscribe_channel': config.get('subscribe_channel', rc.DEFAULT_SUBSCRIBE_CHANNEL),
            'video_tutorial': config.get('video_tutorial', rc.DEFAULT_VIDEO_TUTORIAL),
            'proxy_seller': rc.proxy_seller_url
        }

    def get_count(self) -> dict:
        """聚合下载任务的成功、失败、跳过与取消数量。"""
        count: dict = {'success': 0, 'failure': 0, 'skip': 0, 'cancelled': 0}
        if self.downloader.app is None:
            return count
        for name, value in list(vars(self.downloader.app.statistical_table).items()):
            if not isinstance(value, set):
                continue
            if name.startswith('success_'):
                count['success'] += len(value)
            elif name.startswith('failure_'):
                count['failure'] += len(value)
            elif name.startswith('skip_'):
                count['skip'] += len(value)
        # 链接级解析失败(如频道不存在)仅登记在 task.fail_id 的 -1 哨兵上,不写入 app 级 failure_* 集合。
        # 这里单独把这类失败计入失败总数,使网页"失败"卡片数字与实际可见的失败链接一致,且不污染 app 级统计。
        for _task in list(DownloadTask.TASKS.values()):
            if -1 in _task.fail_id:
                count['failure'] += 1
            count['cancelled'] += len(_task.cancel_id)
        return count

    def get_link_progress(self) -> list:
        """获取每个下载链接的进度与该链接下所有消息成员(含已完成、跳过、失败)。"""
        result: list = []
        try:
            for link, task in list(DownloadTask.TASKS.items()):
                member_num: int = int(task.member_num or 0)
                complete_num: int = int(task.complete_num or 0)
                fail_num: int = int(task.fail_num or 0)
                cancel_num: int = int(task.cancel_num or 0)
                members: list = self.get_members(task=task)
                unfinished: int = len(
                    [i for i in members if i.get('state') in Web.UNFINISHED_STATE]
                )
                # 彻底失败与主动取消的成员都退出进度基数,避免进度永远到不了100%。
                base_num: int = max(member_num - fail_num - cancel_num, 0)
                result.append({
                    'link': str(link),
                    'channel': str(task.chat_id or ''),
                    'channel_name': Web.format_channel(str(task.chat_id or ''), parse_chat_id(task.link)),
                    'complete': complete_num,
                    'member': member_num,
                    'failed': fail_num,
                    'cancelled': cancel_num,
                    'remaining': max(member_num - complete_num - fail_num - cancel_num, 0),
                    'queue': members,
                    'queue_total': unfinished,
                    'total': len(members),
                    'percent': round(complete_num / base_num * 100, 1) if base_num else 0.0
                })
        except Exception as e:
            log.debug(_('Error getting link progress due to "{error}"').format(error=e))
        return result

    def get_members(self, task: DownloadTask) -> list:
        """获取链接下所有消息成员的展示信息。

        仍在队列中的消息可以取到原始消息,用于补全文件名与大小;
        已完成或失败的消息已被移出队列,使用登记时保存的信息。
        """
        result: list = []
        for message_id, member in list(task.member_info.items()):
            item: dict = task.items.get(message_id) or {}
            meta: dict = self.format_queue_message(item, member.get('state')) if item else {}
            result.append({
                # 队列中的消息以实时解析的meta为准,避免默认占位名称遮挡真实文件名。
                'name': meta.get('name') or member.get('name') or _('Message {message_id}').format(
                    message_id=message_id
                ),
                'size': meta.get('size') or member.get('size') or '',
                'size_byte': int(meta.get('size_byte') or member.get('size_byte') or 0),
                'date': member.get('date') or meta.get('date') or '',
                'state': item.get('status') if item else (member.get('state') or DownloadStatus.PENDING),
                'task_id': member.get('task_id'),
                'message_id': message_id,
                'note': member.get('note') or ''
            })
        return result

    def format_queue_message(self, item: dict, state: Union[str, None] = None) -> dict:
        """解析排队消息的展示信息,首次解析后缓存,避免每次轮询重复解析。"""
        meta: Union[dict, None] = item.get('meta')
        if meta is None:
            meta = self.parse_queue_message(item)
            item['meta'] = meta
        meta['state'] = str(state or '')  # 排队状态会变化,不写入缓存。
        return meta

    def parse_queue_message(self, item: dict) -> dict:
        """解析排队消息的名称、大小与日期。"""
        message = item.get('message')
        result: dict = {'name': _('Message ') + str(getattr(message, 'id', '')), 'size': '', 'size_byte': 0, 'date': ''}
        try:
            result['date'] = str(getattr(message, 'date', '') or '')
            if self.downloader.app is None:
                return result
            dtype: Union[str, None] = get_message_dtype(message, self.downloader.app.user_config.download_type)
            if dtype:
                file_size: int = getattr(getattr(message, dtype), 'file_size', 0)
                result['name'] = str(
                    split_path(self.downloader.app.get_temp_file_path(message, dtype)).get('file_name'))
                result['size'] = MetaData.suitable_units_display(file_size)
                result['size_byte'] = file_size
        except Exception as e:
            log.debug(_('Error parsing queued messages due to "{error}"').format(error=e))
        return result

    def get_listeners(self) -> dict:
        """获取已注册的监听下载与监听转发信息。

        Returns:
            dict: download为监听下载的频道链接;forward为监听转发的监听频道与转发频道。
        """
        result: dict = {'download': [], 'forward': []}
        if self.downloader is None:
            return result
        try:
            result['download'] = [str(link) for link in list(self.downloader.listen_download_chat)]
            for rule in list(self.downloader.listen_forward_chat):
                args: list = str(rule).split()
                if len(args) != 2:
                    continue  # 转发规则固定为"监听频道 转发频道"两段,异常规则直接跳过。
                result['forward'].append({'source': args[0], 'target': args[1]})
        except Exception as e:
            log.debug(_('Error getting listen info due to "{error}"').format(error=e))
        return result

    @staticmethod
    def get_notices() -> dict:
        """获取通知中心登记的通知,按类型分组供「通知」板块展示。"""
        return NoticeHub.snapshot()

    def get_storage(self, storage_type: str = '') -> list:
        """读取网页下载/上传存储。

        读取动作需要投递到下载器的事件循环中执行(数据库连接由循环线程持有),
        与移除监听一致:通过run_coroutine_threadsafe投递并等待结果。
        数据库内部会先按目录mtime捷径做一次存在性校验,不存在的条目直接丢弃。
        返回该类型的全部记录;分页与按频道分组由前端完成。

        Args:
            storage_type: 记录类型,download为下载存储,upload为上传存储,为空时返回全部记录。

        Returns:
            list: 记录的展示信息。
        """
        if self.downloader is None:
            return []
        storage_db = getattr(self.downloader, 'storage_database', None)
        if storage_db is None:
            return []
        loop: Union[AbstractEventLoop, None] = getattr(self.downloader, 'loop', None)
        if loop is None or not loop.is_running():
            return []
        try:
            future = asyncio.run_coroutine_threadsafe(
                storage_db.get_storages(storage_type=storage_type or None),
                loop
            )
            storages: list = future.result(timeout=Web.STORAGE_TIMEOUT)
        except Exception as e:
            log.debug(_('Failed to get web records due to "{error}"').format(error=e))
            return []
        self.__fill_storage_chat_names(storages)  # 先把缓存里已有的标题补进记录,展示即为"标题(ID)"。
        return [Web.format_storage(storage) for storage in storages]

    def disk_usage(self) -> dict:
        """返回保存目录所在磁盘的空间信息与缓存目录占用,供存储页展示。

        Windows按盘符根查询:盘符即文件系统边界,与路径中的通配符和中间层级无关。
        类UNIX只有一个根"/",而它可能跨多个挂载点(Docker的bind mount尤甚),
        故裁到保存目录最近的真实目录再查,才能命中真正的文件系统。
        Windows、Linux、macOS 统一由 shutil.disk_usage 读取(内部按平台调用
        GetDiskFreeSpaceEx 或 statvfs),因此读取本身无需按系统分支。

        Returns:
            dict: 磁盘的 directory、total、used、free、percent 及展示文本,
                  外加缓存目录的 cache_directory、cache_size、cache_text。
        """
        directory: str = self.downloader.app.user_config.save_directory if self.downloader.app else ''
        root: str = ''
        if directory:
            if sys.platform == 'win32':
                # Windows:盘符根即目标文件系统,无需解析%CHAT_NAME%等占位符。
                drive, __ = os.path.splitdrive(os.path.abspath(directory))
                root = drive + os.sep if drive else os.sep
            else:
                # 类UNIX:根目录可能跨挂载点,改裁到最近的真实目录再查。
                root = os.path.abspath(directory)
                drive, __ = os.path.splitdrive(root)
                volume: str = drive + os.sep if drive else os.sep
                while root and not os.path.isdir(root):
                    parent = os.path.dirname(root.rstrip(os.sep))
                    if not parent or parent == root:
                        root = ''
                        break
                    root = parent
                if root == volume:
                    root = ''  # 整条路径都不存在,不能拿根目录冒充。
        data: dict = {'directory': directory}
        try:
            usage = shutil.disk_usage(root or os.getcwd())
        except Exception as e:
            log.debug(_('Failed to read disk space due to "{error}"').format(error=e))
            data.update({'total': 0, 'used': 0, 'free': 0, 'percent': 0.0})
        else:
            total: int = int(usage.total)
            used: int = int(usage.used)
            free: int = int(usage.free)
            data.update({
                'total': total,
                'used': used,
                'free': free,
                'percent': round(used * 100 / total, 1) if total else 0.0,
                'used_text': _('Used {size}').format(size=MetaData.suitable_units_display(used)),
                'free_text': _('Free {size}').format(size=MetaData.suitable_units_display(free)),
                'total_text': _('Total {size}').format(size=MetaData.suitable_units_display(total))
            })
        data.update(self.cache_size())
        return data

    def cache_size(self) -> dict:
        """统计缓存目录占用的磁盘空间,并按时间节流避免每次轮询都全盘遍历。

        缓存目录同样支持通配符,故逐级向上裁剪到最近的真实目录再遍历:
        占位符只是其下更深一层的子目录,同属一份缓存。

        Returns:
            dict: cache_directory、cache_size(字节)、cache_text(展示文本)。
        """
        directory: str = self.downloader.app.user_config.temp_directory if self.downloader.app else ''
        result: dict = {
            'cache_directory': directory,
            'cache_size': 0,
            'cache_text': '0.00B'
        }
        if not directory:
            return result
        now: float = time.monotonic()
        if now - self.cache_size_stamp >= Web.CACHE_SIZE_INTERVAL:
            # 先占位再遍历:遍历期间到来的请求直接复用上次结果,避免多线程叠加遍历同一目录。
            self.cache_size_stamp = now
            total: int = 0
            real: str = os.path.abspath(directory)
            drive, __ = os.path.splitdrive(real)
            volume: str = drive + os.sep if drive else os.sep
            while real and not os.path.isdir(real):
                parent: str = os.path.dirname(real.rstrip(os.sep))
                if not parent or parent == real:
                    real = ''
                    break
                real = parent
            if real == volume:
                # 缓存目录整条路径都不存在:不能把整个卷当成缓存统计,否则数字失去意义且遍历极慢。
                real = ''
            if real:
                for walk_root, __, files in os.walk(real):
                    for name in files:
                        try:
                            total += os.path.getsize(os.path.join(walk_root, name))
                        except OSError:
                            continue  # 文件正被下载占用或已删除,跳过即可。
            self.cache_size_value = total
        result['cache_size'] = self.cache_size_value
        result['cache_text'] = MetaData.suitable_units_display(self.cache_size_value)
        return result

    @staticmethod
    def format_storage(storage: TRMDStorage) -> dict:
        """格式化网页记录的展示信息,频道列优先取记录里的标题,与下载板块的"标题(ID)"样式一致。上传记录的扩展名统一转为小写,避免同一后缀因大小写不同在筛选面板中显示为多项。"""
        chat_id: str = str(storage.chat_id) if storage.chat_id is not None else ''
        display_id: str = parse_chat_id(storage.link, chat_id)
        chat_name: str = storage.chat_name or ChatInfo.get(display_id)
        return {
            'storage_id': storage.storage_id,
            'storage_type': storage.storage_type,
            'channel': chat_id,
            'chat': f'{chat_name}({display_id})' if chat_name and display_id else (display_id or Web.UNGROUPED),
            'message_id': storage.message_id if storage.message_id is not None else '',
            'file': storage.file_name,
            'path': storage.file_path,
            'size': MetaData.suitable_units_display(storage.file_size),
            'size_byte': storage.file_size,
            'type': _(normalize_msgid(
                storage.file_type)) if storage.storage_type == StorageType.DOWNLOAD else storage.file_type.lower(),
            'status': _(normalize_msgid(storage.status)),
            'state': storage.status,
            'error': storage.error_msg,
            'link': storage.link,
            'time': datetime.datetime.fromtimestamp(storage.finish_time).strftime(
                '%Y-%m-%d %H:%M:%S') if storage.finish_time else ''
        }

    def __fill_storage_chat_names(self, storages: list) -> None:
        """把ChatInfo缓存中已有的标题补到记录上,并异步回写数据库。

        写入记录时若缓存未命中,chat_name为空,之后该频道被任何下载或上传流程
        缓存过标题;此处读取时补全,让历史记录也显示"标题(ID)"而非裸ID。
        回写只投递不等待,失败不影响本次展示;同一频道只补一次。
        """
        storage_db = getattr(self.downloader, 'storage_database', None)
        loop: Union[AbstractEventLoop, None] = getattr(self.downloader, 'loop', None)
        if storage_db is None or loop is None or not loop.is_running():
            return
        pending: dict = {}
        for storage in storages:
            chat_id: str = str(storage.chat_id or '')
            if not chat_id or storage.chat_name or chat_id in self.filled_chat_ids:
                continue
            title: str = ChatInfo.get(chat_id)
            if title:
                storage.chat_name = title
                pending[chat_id] = title
        if not pending:
            return
        self.filled_chat_ids.update(pending.keys())
        try:
            asyncio.run_coroutine_threadsafe(storage_db.update_chat_names(pending), loop)
        except Exception as e:
            log.debug(_('Failed to write back the channel title in web records due to "{error}"').format(
                error=e
            ))

    def remove_listener(self, kind: str, link: str) -> dict:
        """按网页面板的请求移除已注册的监听下载或监听转发。

        移除动作需要在下载器的事件循环中执行,才能安全地让用户端向机器人发送命令,
        而网页面板运行在独立的HTTP服务线程中,因此把协程投递到事件循环并等待结果。

        Args:
            kind: 监听类型,download为监听下载,forward为监听转发。
            link: 监听下载为频道链接;监听转发为"监听频道 转发频道"。

        Returns:
            dict: status为是否移除成功,失败时e_code为失败原因。
        """
        if self.downloader is None:
            return {'status': False, 'e_code': _('Web panel not linked to TRMD.')}
        loop: Union[AbstractEventLoop, None] = self.downloader.loop
        if loop is None or not loop.is_running():
            return {'status': False, 'e_code': _('TRMD not running, cannot remove listener.')}
        future = asyncio.run_coroutine_threadsafe(
            self.downloader.cancel_listen_from_web(kind=kind, link=link),
            loop
        )
        try:
            return future.result(timeout=Web.REMOVE_LISTEN_TIMEOUT)
        except Exception as e:
            log.debug(_('Failed to remove listener due to "{error}"').format(error=e))
            return {'status': False, 'e_code': _('Remove listener timed out, please retry later.')}

    def set_pause(self, paused: bool) -> dict:
        """按网页面板的请求切换全局暂停状态。

        切换标志与暂停事件必须在下载器的事件循环线程内完成,
        网页面板运行在独立的HTTP服务线程中,因此通过call_soon_threadsafe把动作投递到事件循环执行。

        Args:
            paused: True为暂停,False为恢复。

        Returns:
            dict: status为是否切换成功,失败时e_code为失败原因。
        """
        if self.downloader.app is None:
            return {'status': False, 'e_code': _('Config not loaded, cannot pause.')}
        if self.downloader is None:
            return {'status': False, 'e_code': _('Web panel not linked to TRMD.')}
        loop: Union[AbstractEventLoop, None] = self.downloader.loop
        if loop is None or not loop.is_running():
            return {'status': False, 'e_code': _('TRMD not running, cannot pause.')}

        def apply(_paused: bool) -> None:
            # 同一闭包内顺序切换标志与事件,避免HTTP线程读到不一致的中间状态。
            self.downloader.app.is_paused = _paused
            if _paused:
                self.downloader.pause_event.clear()
            else:
                self.downloader.pause_event.set()

        loop.call_soon_threadsafe(apply, paused)  # 投递到事件循环线程执行,无需等待即可确认已入队。
        return {'status': True}

    def cancel_task(
            self,
            link: Union[str, int, None] = None,
            message_id: Union[int, str, None] = None,
            chat_id: Union[int, str, None] = None
    ) -> dict:
        """按网页面板请求取消下载任务。

        取消需要标记任务状态并登记传输取消键,必须在下载器的事件循环线程内完成,
        因此通过call_soon_threadsafe把请求投递到事件循环执行。

        Args:
            link: 链接,与message_id同时给出时取消该链接下指定消息,单独给出时取消整个链接。
            message_id: 消息ID,需与link同时给出。
            chat_id: 频道ID,单独给出时取消该频道下全部下载;三者均不给出时取消全部。

        Returns:
            dict: status为是否受理成功,失败时e_code为失败原因。
        """
        if self.downloader is None:
            return {'status': False, 'e_code': _('Web panel not linked to TRMD.')}
        loop: Union[AbstractEventLoop, None] = self.downloader.loop
        if loop is None or not loop.is_running():
            return {'status': False, 'e_code': _('TRMD not running, cannot cancel tasks.')}
        loop.call_soon_threadsafe(self.downloader.cancel_task_from_web, link, message_id, chat_id)
        return {'status': True}

    def cancel_upload_task(
            self,
            chat_id: Union[str, int, None] = None,
            file_path: Union[str, None] = None
    ) -> dict:
        """按网页面板请求取消上传任务。

        与下载取消同理,通过call_soon_threadsafe投递到事件循环线程执行。

        Args:
            chat_id: 频道ID,单独给出时取消该频道下全部上传。
            file_path: 文件路径,给出时取消单个上传任务;两者均不给出时取消全部。

        Returns:
            dict: status为是否受理成功,失败时e_code为失败原因。
        """
        if self.downloader is None:
            return {'status': False, 'e_code': _('Web panel not linked to TRMD.')}
        loop: Union[AbstractEventLoop, None] = self.downloader.loop
        if loop is None or not loop.is_running():
            return {'status': False, 'e_code': _('TRMD not running, cannot cancel tasks.')}
        loop.call_soon_threadsafe(self.downloader.cancel_upload_from_web, chat_id, file_path)
        return {'status': True}

    def __adjust_client_semaphores(self, download: int, upload: int) -> None:
        """按新的并发数调整客户端传输信号量的额度。

        只调整额度而不是新建信号量:新建会丢弃正在传输所占用的名额,导致"旧的活跃数 + 新的额度"
        叠加超限。调整额度时正在进行的传输仍在同一个闸门内,降低并发后新的传输会排队等待。

        Args:
            download: 最大下载并发数。
            upload: 最大上传并发数。
        """
        client = getattr(self.downloader.app, 'client', None)
        if client is None:
            return
        try:
            # 2.2.27移除了Client.loop属性,改用下载器持有的事件循环(同__remove_listen处),
            # 保持跨线程call_soon_threadsafe语义,不退化为在web线程直接改信号量额度。
            loop = getattr(getattr(self, 'downloader', None), 'loop', None)

            def adjust() -> None:
                client.get_file_semaphore.set_limit(download)
                client.save_file_semaphore.set_limit(upload)

            if loop is not None and hasattr(loop, 'call_soon_threadsafe'):
                loop.call_soon_threadsafe(adjust)
            else:
                adjust()
        except Exception as e:
            log.warning(_('Failed to update the concurrency semaphore at runtime due to "{error}"').format(
                error=e
            ))

    def __wake_upload_waiters(self) -> None:
        """唤醒排队等待上传名额的任务,让它们按新的并发上限重新检查。

        上传任务用uploader.event.wait()阻塞等待名额,该事件只在一次上传结束(成功或失败)时被set;
        因此只修改max_upload_task并不会唤醒它们,队列里已排队的任务会一直睡着,直到下次有上传结束
        或新命令进来才开始——表现为"改了并发但当前上传数不变"。
        """
        uploader = getattr(self.downloader, 'uploader', None)
        if uploader is None:
            return
        loop = getattr(self.downloader, 'loop', None)
        if loop is None or not loop.is_running():
            return  # 没有运行中的事件循环就不会有任务在等待,且跨线程操作asyncio对象并不安全。
        try:
            loop.call_soon_threadsafe(lambda: uploader.notify_waiters())
        except Exception as e:
            log.warning(_('Failed to wake up queued upload tasks due to "{error}"').format(
                error=e
            ))

    def apply_runtime_fields(self, config: dict) -> None:
        """将保存目录、并发、重试、下载类型与代理热应用到运行内存与客户端,其余字段重启后生效。"""
        user_config = self.downloader.app.user_config
        user_config.save_directory = config['save_directory']
        user_config.max_download_task = config['max_tasks']['download']
        user_config.max_upload_task = config['max_tasks']['upload']
        user_config.max_download_retries = config['max_retries']['download']
        user_config.max_upload_retries = config['max_retries']['upload']
        user_config.download_type = user_config.config['download_type']
        user_config.proxy = config['proxy']
        user_config.enable_proxy = bool(config['proxy'].get('enable_proxy'))
        self.__adjust_client_semaphores(config['max_tasks']['download'], config['max_tasks']['upload'])
        self.__wake_upload_waiters()
        self.__apply_runtime_proxy()

    def __apply_runtime_proxy(self) -> None:
        """运行中代理实际变化时,重设客户端代理并重启存活会话,使新连接经新代理拨号。"""
        user_config = self.downloader.app.user_config
        try:
            proxy = normalize_proxy(user_config.proxy if user_config.enable_proxy else None)
        except (TypeError, ValueError) as e:
            log.warning(_('Failed to parse the proxy configuration at runtime due to "{error}"').format(error=e))
            return
        clients = [
            client for client in (getattr(self.downloader.app, 'client', None), getattr(self.downloader, 'bot', None))
            if client is not None
        ]
        if all(client.proxy == proxy for client in clients):
            return
        loop = getattr(self.downloader, 'loop', None)
        if loop is None or not loop.is_running():
            return
        asyncio.run_coroutine_threadsafe(self.__restart_proxy_sessions(clients, proxy), loop)

    @staticmethod
    async def __restart_proxy_sessions(clients: list, proxy) -> None:
        """在事件循环线程内重设各客户端代理并重启其全部存活会话。

        先统一设置全部客户端代理再逐个重启：若串行“设置A、等A重启完、再设置B”，
        自动重连循环会在等待期间继续用B的旧代理空转，拖慢整体切换速度。

        此处实现完全依赖kurigram的client.proxy setter、session.connection.proxy与session.restart()，
        2.2.28起的后续提交均未改动这些契约，故热切不会因升级失效；但restart()在_stop()后引入了_transport_error_count退避休眠，可能使错误代理切回正确代理的收敛略慢（不报错）。

        *升级kurigram时需重点复核Session.restart()签名与Connection.proxy属性。
        """
        for client in clients:
            client.proxy = proxy
        for client in clients:
            sessions = [client.session] if client.session is not None else []
            sessions.extend(client.sessions.values())
            sessions.extend(client.media_sessions.values())
            for session in sessions:
                if session.connection is not None and session.connection.proxy == proxy:
                    continue  # 自动重连已用新代理建好连接,跳过重启,避免多断一次。
                try:
                    await session.restart()
                except Exception as e:
                    log.warning(
                        _('Failed to restart the client connection at runtime due to "{error}"').format(error=e))

    def get_upload_tasks(self, tasks: Union[list, None] = None) -> list:
        """获取上传任务的概要信息,并按进度条任务ID补全上传进度。"""
        result: list = []
        live: dict = {}
        for item in tasks if tasks is not None else self.get_tasks():
            live[item.get('id')] = item
        try:
            for task in list(UploadTask.TASKS):
                status = getattr(task.status, 'value', task.status)
                done: bool = status in (UploadStatus.SUCCESS, UploadStatus.SENT)
                progress: dict = live.get(getattr(task, 'task_id', None)) or {}
                size: str = MetaData.suitable_units_display(task.file_size)
                info: str = progress.get('info', '')
                if not info and done:
                    info = f'{size}/{size}'  # 进度条任务已在完成时移除,用文件自身大小回填。
                result.append({
                    'file': task.file_name,
                    'path': task.file_path,
                    'chat': Web.format_channel(str(task.chat_id)) if task.chat_id else Web.UNGROUPED,
                    'channel': str(task.chat_id) if task.chat_id else Web.UNGROUPED,
                    'size': size,
                    'size_byte': int(task.file_size),
                    'status': str(status),
                    'state': str(status),  # 原始状态,供网页面板区分上传中、已完成、失败。
                    'task_id': getattr(task, 'task_id', None),
                    'completed': progress.get('completed', task.file_size if done else 0),
                    'percent': progress.get('percent', 100.0 if done else 0.0),
                    'info': info,
                    'speed': progress.get('speed', ''),
                    'speed_value': progress.get('speed_value', 0),
                    'remaining': progress.get('remaining', ''),
                    'error': task.error_msg if task.error_msg else ''
                })
        except Exception as e:
            log.debug(_('Error getting upload tasks due to "{error}"').format(error=e))
        return result

    @staticmethod
    def get_summary(links: list, tasks: list) -> dict:
        """汇总所有任务的总体进度。

        总量取未失败成员的字节之和(包含排队、已完成、跳过),
        而不是只统计正在下载的任务,避免总进度随着任务开始下载而不断变大;
        彻底失败(重试耗尽)的成员不再计入总量,避免进度被永久拉低。

        Args:
            links: get_link_progress返回的链接进度。
            tasks: 进度条中正在下载的任务。

        Returns:
            dict: 总体进度。
        """
        live: dict = {task.get('id'): task for task in tasks}
        completed: int = 0
        total: int = 0
        speed: float = 0.0
        for link in links:
            for member in link.get('queue') or []:
                state: str = str(member.get('state') or '')
                note: str = str(member.get('note') or '')
                if state in (DownloadStatus.FAILURE, DownloadStatus.CANCELLED):
                    continue  # 彻底失败与主动取消的成员不再计入总量与速度,避免进度被拉低或无法归零。
                if state == DownloadStatus.SKIP and note:
                    continue  # 不支持或被忽略的类型(已取消)的跳过成员不再计入总量,因为它们本就不会被下载;文件已存在(已下载)的跳过不带note,仍计入总量。
                size: int = int(member.get('size_byte') or 0)
                total += size
                if state in (DownloadStatus.SUCCESS, DownloadStatus.SKIP):
                    completed += size
                    continue
                if state == DownloadStatus.DOWNLOADING:
                    completed += int(live.get(member.get('task_id'), {}).get('completed') or 0)
        for task in tasks:
            speed += task.get('speed_value', 0)
        remaining: Union[float, None] = None
        if speed and total > completed:
            remaining: Union[float, None] = (total - completed) / speed
        return {
            'completed': completed,
            'total': total,
            'percent': round(completed / total * 100, 1) if total else 0.0,
            'info': f'{MetaData.suitable_units_display(completed)}/{MetaData.suitable_units_display(total)}',
            'speed': f'{MetaData.suitable_units_display(speed)}/s' if speed else '',
            'remaining': Web.format_seconds(remaining)
        }

    @staticmethod
    def format_channel(channel: str, display: str = '') -> str:
        """格式化频道的显示名称,有标题时显示为"标题(显示值)"。

        channel为标题缓存键(下载流程以小写口径写入缓存),display为括号内的显示值,
        默认同channel;传入时用于保留链接中的原始大小写,与网页面板存储记录一致。
        """
        if not channel or channel == Web.UNGROUPED:
            return Web.UNGROUPED
        title: str = ChatInfo.get(channel)
        _display: str = display or channel
        return f'{title}({_display})' if title else _display

    def get_tasks(self) -> list:
        """读取进度条中正在进行的任务。"""
        tasks: list = []
        for task in self.downloader.pb.progress.tasks:
            item: dict = {
                'id': task.id,
                'type': str(task.description),
                'channel': str(task.fields.get('channel', '')) or Web.UNGROUPED,
                'channel_name': Web.format_channel(str(task.fields.get('channel', ''))),
                'filename': str(task.fields.get('fullname') or task.fields.get('filename', '')),
                'info': str(task.fields.get('info', '')),
                'completed': int(task.completed),
                'total': int(task.total) if task.total else 0,
                'percent': round(task.percentage, 1),
                'speed': f'{MetaData.suitable_units_display(task.speed)}/s' if task.speed else '',
                'speed_value': task.speed if task.speed else 0,
                'remaining': self.format_seconds(task.time_remaining)
            }
            tasks.append(item)
        return tasks

    def snapshot(self, section: str = '') -> dict:
        """生成供网页面板展示的进度数据。

        section为前端当前所在的板块:links(链接成员数组)仅下载板块需要,
        notices仅通知板块需要,按板块下发,避免停在其他板块时每秒白传大数据;
        计数、进度条、上传任务、监听、暂停状态等体积小且顶栏常驻,恒发。
        不带section参数时(旧版页面)按全量返回,保持兼容。
        """
        need_links: bool = section in ('', 'download')  # 成员数组是快照里最大的数据,只有下载页用得到。
        need_notices: bool = section in ('', 'notice')  # 通知同样是大块数据,只有通知页用得到。
        try:
            all_tasks: list = self.get_tasks()
            uploads: list = self.get_upload_tasks(tasks=all_tasks)
            upload_ids: set = {item.get('task_id') for item in uploads if item.get('task_id') is not None}
            tasks: list = [item for item in all_tasks if item.get('id') not in upload_ids]  # 上传进度条任务不纳入下载统计。
            result: dict = {
                'count': self.get_count(),
                'is_paused': bool(self.downloader.app.is_paused) if self.downloader.app else False,  # 全局暂停状态,供前端展示与切换。
                'outer_links': self.get_outer_links(),  # 顶栏菜单使用的外部链接。
                'save_directory': self.downloader.app.user_config.save_directory if self.downloader.app else '',
                'max_tasks': {
                    'download': self.downloader.app.user_config.max_download_task if self.downloader.app else 3,
                    'upload': self.downloader.app.user_config.max_upload_task if self.downloader.app else 3
                },
                'max_retries': {
                    'download': self.downloader.app.user_config.max_download_retries if self.downloader.app else 5,
                    'upload': self.downloader.app.user_config.max_upload_retries if self.downloader.app else 3
                },
                'tasks': tasks,
                'uploads': uploads,
                'listeners': self.get_listeners(),
                'connection_status': ConnectionStatus.get_status()
            }
            if need_links:
                links: list = self.get_link_progress()
                result['summary'] = self.get_summary(links=links, tasks=tasks)
                result['queue'] = sum(link.get('remaining', 0) for link in links)  # 所有链接待下载的消息总数。
                result['links'] = links
            if need_notices:
                result['notices'] = self.get_notices()
            return result
        except Exception as e:
            log.debug(_('Error generating progress data due to "{error}"').format(error=e))
            result: dict = {
                'count': {'success': 0, 'failure': 0, 'skip': 0},
                'is_paused': bool(self.downloader.app.is_paused) if self.downloader.app else False,  # 全局暂停状态,供前端展示与切换。
                'outer_links': self.get_outer_links(),
                'save_directory': self.downloader.app.user_config.save_directory if self.downloader.app else '',
                'max_tasks': {
                    'download': self.downloader.app.user_config.max_download_task if self.downloader.app else 3,
                    'upload': self.downloader.app.user_config.max_upload_task if self.downloader.app else 3
                },
                'max_retries': {
                    'download': self.downloader.app.user_config.max_download_retries if self.downloader.app else 5,
                    'upload': self.downloader.app.user_config.max_upload_retries if self.downloader.app else 3
                },
                'tasks': [],
                'uploads': [],
                'listeners': {'download': [], 'forward': []},
                'connection_status': ConnectionStatus.get_status()
            }
            if need_links:
                result['summary'] = self.get_summary(links=[], tasks=[])
                result['queue'] = 0
                result['links'] = []
            if need_notices:
                result['notices'] = self.get_notices()
            return result

    @staticmethod
    def make_qr_svg(url: str) -> str:
        """把登录链接渲染成SVG字符串,前端直接内嵌显示。"""
        try:
            import qrcode
            import qrcode.image.svg

            image = qrcode.make(
                url,
                image_factory=qrcode.image.svg.SvgPathImage,
                box_size=10,
                border=2
            )
            stream = io.BytesIO()
            image.save(stream)
            return stream.getvalue().decode('UTF-8')
        except Exception as e:  # noqa: BLE001.
            raise LoginError(WebLoginError.QR_FAILED) from e

    @staticmethod
    def error_code(exc: Exception) -> str:
        """把Kurigram异常映射为前端可识别的错误码。"""
        if isinstance(exc, FloodWait):
            return WebLoginError.FLOOD_WAIT
        if isinstance(exc, PhoneNumberInvalid):
            return WebLoginError.PHONE_INVALID
        if isinstance(exc, PhoneCodeInvalid):
            return WebLoginError.CODE_INVALID
        if isinstance(exc, PhoneCodeExpired):
            return WebLoginError.CODE_EXPIRED
        if isinstance(exc, AuthTokenExpired):
            return WebLoginError.QR_EXPIRED
        if isinstance(exc, BadRequest):
            return WebLoginError.BAD_REQUEST
        if isinstance(exc, (asyncio.TimeoutError, TimeoutError)):
            return WebLoginError.LOGIN_TIMEOUT
        if isinstance(exc, (ConnectionError, OSError)):
            return WebLoginError.NETWORK_ERROR
        return WebLoginError.LOGIN_FAILED

    def init_login(self, downloader) -> None:
        """初始化网页登录状态机字段,配置向导复用Web实例时由主流程补调。"""
        self.client = downloader.app.client
        self.loop = downloader.loop
        self.state = WebLoginState()
        self.inputs: asyncio.Queue = asyncio.Queue()
        self.login_task: Union[asyncio.Task, None] = None

    def start_login(self) -> None:
        """启动登录状态机驱动协程。"""
        if self.login_task is None or self.login_task.done():
            self.login_task = self.loop.create_task(self.drive())

    def close_login(self) -> None:
        """停止登录状态机驱动协程。"""
        task = self.login_task
        self.login_task = None
        if task is not None and not task.done():
            task.cancel()

    async def wait_ready(self) -> pyrogram.types.User:
        """等待网页授权完成并返回已登录用户,向外抛出登录过程中的致命异常。"""
        await self.state.done.wait()
        if self.state.fatal is not None:
            raise self.state.fatal
        return self.state.user

    def login_snapshot(self) -> dict:
        """生成供前端轮询的登录状态快照,可在HTTP线程中安全调用。"""
        state = self.state
        now = time.monotonic()
        result = {
            WebLoginKey.PHASE: state.phase,
            WebLoginKey.SERVER_TIME: time.time(),
            WebLoginKey.ERROR: state.error,
            WebLoginKey.ACCOUNT: state.account,
            WebLoginKey.ATTEMPT: state.attempt,
            WebLoginKey.STEP: state.step,
            WebLoginKey.MODE: state.mode,
            WebLoginKey.QR_SVG: state.qr_svg,
            WebLoginKey.TOKEN: state.token,
            WebLoginKey.EXPIRES: state.expires,
            WebLoginKey.CHANNEL: state.channel,
            WebLoginKey.LENGTH: state.length,
            WebLoginKey.RESEND_AT: None if not state.resend_at else time.time() + max(0, state.resend_at - now),
            WebLoginKey.PASSWORD_HINT: state.password_hint,
            WebLoginKey.RETRY_AFTER: max(0, math.ceil(state.flood_until - now)),
            WebLoginKey.PHONE_AFTER: max(0, math.ceil(state.next_phone - now))
        }
        state.touched = now
        return result

    def dispatch(self, payload: dict) -> dict:
        """把HTTP请求投递到主事件循环,避免HTTP线程持有Telegram连接。"""
        future = asyncio.run_coroutine_threadsafe(self.action(payload), self.loop)
        return future.result(timeout=70)

    async def action(self, payload: dict) -> dict:
        """校验前端动作并投递到状态机,处理完成后返回最新快照。"""
        if not isinstance(payload, dict):
            raise LoginError(WebLoginError.BAD_REQUEST)
        state = self.state
        op = str(payload.get('action') or '')
        if op == WebLoginAction.RETRY and state.phase == WebLoginPhase.UNAVAILABLE:
            event = (WebLoginEvent.RETRY, None)
        elif op == WebLoginAction.START:
            if state.phase not in (WebLoginPhase.REQUIRED, WebLoginPhase.UNAVAILABLE) or state.attempt:
                raise LoginError(WebLoginError.LOGIN_BUSY, 409)
            now = time.monotonic()
            method = str(payload.get('method') or '')
            phone = str(payload.get('phone') or '')
            if method not in (WebLoginMethod.QR, WebLoginMethod.PHONE):
                raise LoginError(WebLoginError.PHONE_INVALID)
            # next_phone仅为防手机号重复发码的本地冷却,不能限制切换到二维码登录;flood_until为Telegram风控仍生效。
            if now < state.flood_until or (method == WebLoginMethod.PHONE and now < state.next_phone):
                raise LoginError(WebLoginError.FLOOD_WAIT, 429)
            if method == WebLoginMethod.PHONE:
                if not re.fullmatch(r'\+[1-9][0-9]{4,14}', phone):
                    raise LoginError(WebLoginError.PHONE_INVALID)
                state.next_phone = now + 30
            elif phone:
                raise LoginError(WebLoginError.BAD_REQUEST)
            # 立即进入starting过渡态并返回快照,由drive后台执行connect/send_code,
            # 前端先显示"正在发送验证码"中间态,避免乐观跳验证码页后再被错误弹回。
            state.attempt = secrets.token_urlsafe(24)
            state.mode = method
            state.error = None
            state.phase = WebLoginPhase.STARTING
            # 事件携带本次attempt,drive处理时据此判断尝试是否已被切换方式或取消作废。
            self.inputs.put_nowait((WebLoginAction.START, (method, phone, state.attempt), None))
            return self.login_snapshot()
        elif op == WebLoginAction.MODE:
            method = str(payload.get('method') or '')
            if method not in (WebLoginMethod.QR, WebLoginMethod.PHONE):
                raise LoginError(WebLoginError.PHONE_INVALID)
            if state.phase not in (
                    WebLoginPhase.REQUIRED, WebLoginPhase.UNAVAILABLE,
                    WebLoginPhase.QR, WebLoginPhase.CODE,
                    WebLoginPhase.PASSWORD, WebLoginPhase.STARTING
            ):
                raise LoginError(WebLoginError.LOGIN_BUSY, 409)
            if state.attempt and payload.get('attempt') != state.attempt:
                raise LoginError(WebLoginError.STALE_ATTEMPT, 409)
            # 立即同步目标方式与required阶段并清空旧尝试,让当前页面与所有设备下一次轮询即可恢复可用;
            # 旧连接和扫码任务的清理交由drive异步完成,不再阻塞本次响应。
            state.mode = method
            state.error = None
            state.qr_svg = ''  # 同步清掉旧码展示字段,防止切向扫码页的窗口期闪现上一次二维码。
            state.token = ''
            state.attempt = ''
            state.password_hint = ''
            state.phase = WebLoginPhase.REQUIRED
            state.step += 1
            self.inputs.put_nowait((WebLoginAction.MODE, method, None))
            return self.login_snapshot()
        else:
            if (not state.attempt or payload.get('attempt') != state.attempt
                    or type(payload.get('step')) is not int or payload.get('step') != state.step):
                raise LoginError(WebLoginError.STALE_ATTEMPT, 409)
            value = payload.get('value')
            if op == WebLoginAction.CANCEL:
                # 立即同步回退required并清空attempt,使"更换手机号"等取消操作无需等待后台连接超时;
                # 旧连接和扫码任务的清理交由drive异步完成。
                state.attempt = ''
                state.qr_svg = ''
                state.token = ''
                state.error = None
                state.password_hint = ''
                state.phase = WebLoginPhase.REQUIRED
                state.step += 1
                self.inputs.put_nowait((WebLoginAction.CANCEL, None, None))
                return self.login_snapshot()
            elif op == WebLoginAction.RESEND and state.phase == WebLoginPhase.CODE:
                event = (WebLoginAction.RESEND, None)
            elif op == WebLoginAction.CODE and state.phase == WebLoginPhase.CODE:
                if not isinstance(value, str) or not value.strip() or len(value.encode('UTF-8')) > 256:
                    raise LoginError(WebLoginError.BAD_REQUEST)
                event = (WebLoginAction.CODE, value.strip())
            elif op == WebLoginAction.PASSWORD and state.phase == WebLoginPhase.PASSWORD:
                if not isinstance(value, str) or not value or len(value.encode('UTF-8')) > 1024:
                    raise LoginError(WebLoginError.BAD_REQUEST)
                event = (WebLoginAction.PASSWORD, value)
            else:
                raise LoginError(WebLoginError.STALE_ATTEMPT, 409)
        future = self.loop.create_future()
        self.inputs.put_nowait((event[0], event[1], future))
        await future
        return self.login_snapshot()

    async def __check_existing_session(self) -> bool:
        """连接并用本地session校验登录态;返回True表示已恢复登录或遇致命错误,drive应结束。"""
        state = self.state
        try:
            await asyncio.wait_for(self.connect(), timeout=Web.LOGIN_START_TIMEOUT)
            me = await asyncio.wait_for(self.client.get_me(), timeout=Web.LOGIN_START_TIMEOUT)
        except Unauthorized:
            state.phase = WebLoginPhase.REQUIRED
            state.error = None
            await self.terminate()
            return False
        except OperationalError as e:
            state.fatal = e  # 多开共用SESSION等数据库锁异常,交由wait_ready向外抛给主流程。
            state.done.set()
            return True
        except Exception as e:  # noqa: BLE001.
            if state.phase not in (WebLoginPhase.CHECKING, WebLoginPhase.UNAVAILABLE):
                await self.terminate()
                return False  # 校验期间已被切换方式或进入其他阶段,不再回写过期失败结果。
            state.phase = WebLoginPhase.UNAVAILABLE
            state.error = Web.error_code(e)
            await self.terminate()
            log.warning(_('Telegram connection check failed due to "{error}"').format(error=Web.error_code(e)))
            return False
        if isinstance(me, pyrogram.types.User):
            await self.finish(me)
            return True
        await self.terminate()
        state.phase = WebLoginPhase.SETUP
        return True

    def __drain_inputs(self) -> None:
        """唤醒队列里仍在等待响应的请求,避免drive结束(恢复登录)后action()挂起。"""
        while not self.inputs.empty():
            try:
                _, _, future = self.inputs.get_nowait()
            except asyncio.QueueEmpty:
                break
            if future is not None and not future.done():
                future.set_result(None)

    async def drive(self) -> None:
        """在事件循环上驱动网页登录状态机。"""
        state = self.state
        if await self.__check_existing_session():
            self.__drain_inputs()
            return

        qr_task = None
        while True:
            try:
                action, value, future = await asyncio.wait_for(
                    self.inputs.get(), timeout=Web.UNAVAILABLE_RETRY_INTERVAL
                )
            except asyncio.TimeoutError:
                # 空闲且停在unavailable时自动重连校验本地session,实现来网自愈;
                # 与手动RETRY同处drive串行循环,不会并发判断或堆积事件。
                if state.phase == WebLoginPhase.UNAVAILABLE and await self.__check_existing_session():
                    self.__drain_inputs()
                    return
                continue
            state.touched = time.monotonic()
            try:
                if action == WebLoginEvent.RETRY:
                    # 重新连接:先用本地session重连校验,已授权则直接恢复登录,避免有session却被踢去重新登录。
                    if await self.__check_existing_session():
                        self.__drain_inputs()
                        return
                elif action == WebLoginAction.START:
                    method, phone, start_attempt = value
                    if (state.attempt != start_attempt or state.phase != WebLoginPhase.STARTING
                            or state.mode != method):
                        continue  # 排队期间已被切换方式或取消,不再执行这次已作废的启动。
                    try:
                        await asyncio.wait_for(self.connect(), timeout=Web.LOGIN_START_TIMEOUT)
                        # 连接期间已被切换方式或取消时视为过期启动,不再生成二维码或继续发码,交由后续队列任务清理。
                        if state.attempt != start_attempt or state.phase != WebLoginPhase.STARTING or state.mode != method:
                            await self.terminate()
                            continue
                        if method == WebLoginMethod.QR:
                            qr_task = self.loop.create_task(self.wait_qr(QRLogin(self.client, []), start_attempt))
                        else:
                            sent_code = await asyncio.wait_for(
                                self.client.send_code(phone), timeout=Web.LOGIN_START_TIMEOUT
                            )
                            if state.attempt != start_attempt or state.phase != WebLoginPhase.STARTING or state.mode != method:
                                await self.terminate()
                                continue
                            state.phone = phone
                            state.phone_code_hash = sent_code.phone_code_hash
                            state.channel = str(getattr(sent_code.type, 'name', '') or 'app').lower()
                            state.length = getattr(sent_code, 'length', None)
                            state.resend_at = time.monotonic() + (getattr(sent_code, 'timeout', None) or 60)
                            state.phase = WebLoginPhase.CODE
                    except BaseException as exc:
                        current: bool = (
                            state.attempt == start_attempt
                            and state.phase == WebLoginPhase.STARTING
                            and state.mode == method
                        )
                        if current:
                            # 启动失败(connect/send_code异常或取消)清理attempt并回退phase,
                            # 否则残留attempt会让后续START一直被判LOGIN_BUSY。
                            state.attempt = ''
                            state.phase = WebLoginPhase.REQUIRED
                        if isinstance(exc, (asyncio.CancelledError, OperationalError)):
                            raise
                        if isinstance(exc, Exception) and not current:
                            # 已被切换方式或取消的过期尝试失败,不再回写状态或错误提示。
                            continue
                        raise
                elif action == WebLoginEvent.QR_FAILED:
                    qr_attempt, qr_error = value
                    qr_task = None
                    if state.attempt != qr_attempt:
                        continue  # 已切换方式或取消的扫码任务失败,忽略其结果。
                    if isinstance(qr_error, SessionPasswordNeeded):
                        state.error = None
                        state.phase = WebLoginPhase.PASSWORD
                        state.step += 1
                        try:
                            state.password_hint = await self.client.get_password_hint()
                        except Exception:  # noqa: noqa.
                            state.password_hint = ''
                    else:
                        state.error = Web.error_code(qr_error)
                        state.phase = WebLoginPhase.UNAVAILABLE
                        state.attempt = ''
                        log.warning(_('QR login failed due to "{error}"').format(error=qr_error))
                        await self.terminate()
                elif action in (WebLoginAction.CANCEL, WebLoginAction.MODE):
                    if qr_task is not None:
                        qr_task.cancel()
                        try:
                            await asyncio.wait_for(
                                asyncio.gather(qr_task, return_exceptions=True),
                                timeout=Web.QR_STOP_TIMEOUT
                            )
                        except asyncio.TimeoutError:
                            log.debug(_('QR task stop timed out.'))
                    qr_task = None
                    # 仅在没有新尝试接替且尚未登录成功时清理状态并断开旧连接,避免覆盖随后立即发起的START或已完成登录。
                    if not state.attempt and state.phase != WebLoginPhase.CONNECTED:
                        state.qr_svg = ''
                        state.token = ''
                        state.error = None
                        state.password_hint = ''
                        state.phase = WebLoginPhase.REQUIRED
                        await self.terminate()
                    continue
                elif action == WebLoginAction.RESEND:
                    if state.resend_at and time.monotonic() < state.resend_at:
                        raise LoginError(WebLoginError.RESEND_UNAVAILABLE, 409)
                    # 断开重连走干净会话再发码,与START一致,避免旧连接上重复send_code不投递验证码。
                    await self.terminate()
                    await asyncio.wait_for(self.connect(), timeout=Web.LOGIN_START_TIMEOUT)
                    sent_code = await asyncio.wait_for(
                        self.client.send_code(state.phone), timeout=Web.LOGIN_START_TIMEOUT
                    )
                    state.phone_code_hash = sent_code.phone_code_hash
                    state.channel = str(getattr(sent_code.type, 'name', '') or 'app').lower()
                    state.length = getattr(sent_code, 'length', None)
                    state.resend_at = time.monotonic() + (getattr(sent_code, 'timeout', None) or 60)
                    state.error = None
                elif action in (WebLoginEvent.QR_RESULT, WebLoginAction.CODE, WebLoginAction.PASSWORD):
                    if action == WebLoginEvent.QR_RESULT:
                        qr_task = None
                        qr_attempt, signed_in = value
                        if state.attempt != qr_attempt:
                            continue  # 已切换方式或取消的扫码结果,不再执行登录。
                    elif action == WebLoginAction.CODE:
                        signed_in = await self.client.sign_in(
                            state.phone,
                            state.phone_code_hash,
                            value
                        )
                    else:
                        signed_in = await self.client.check_password(value)
                    if isinstance(signed_in, pyrogram.types.TermsOfService):
                        await self.client.accept_terms_of_service(signed_in.id)
                        signed_in = await self.client.get_me()
                    if not isinstance(signed_in, pyrogram.types.User):
                        raise LoginError(WebLoginError.SIGNUP_UNSUPPORTED)
                    await self.finish(signed_in)
                state.step += 1
            except SessionPasswordNeeded:
                state.phase = WebLoginPhase.PASSWORD
                state.error = None
                state.step += 1
                try:
                    state.password_hint = await self.client.get_password_hint()
                except Exception:  # noqa.
                    state.password_hint = ''
            except LoginError as e:
                state.error = e.code
                log.debug(_('Web login step failed due to "{error}"').format(error=e.code))
                if e.code == WebLoginError.FLOOD_WAIT:
                    now = time.monotonic()
                    state.flood_until = max(state.flood_until, now + 60)
            except OperationalError as e:
                state.fatal = e  # 交由wait_ready向外抛给主流程,命中MULTI_SESSION_TIP。
                state.done.set()
                return
            except Exception as e:
                code = Web.error_code(e)
                state.error = code
                if code == WebLoginError.FLOOD_WAIT:
                    state.flood_until = max(
                        state.flood_until,
                        time.monotonic() + max(1, getattr(e, 'value', 60))
                    )
                log.warning(_('Telegram login step failed due to "{error}"').format(error=code))
            finally:
                if future is not None and not future.done():
                    future.set_result(None)

    async def wait_qr(self, qr_login: QRLogin, attempt: str) -> None:
        """生成二维码并循环等待扫码,过期或超时自动刷新(照搬终端authorize_qr的QR逻辑)。"""
        state = self.state
        timeout = Web.QR_WAIT_TIMEOUT

        async def recreate() -> bool:
            try:
                await asyncio.wait_for(qr_login.recreate(), timeout=timeout)
                return True
            except Exception as _e:  # noqa: BLE001. 本地落回可重试的required,避免静默卡starting,也不进入UNAVAILABLE的5秒自动重连计时;CancelledError为BaseException不受影响。
                if state.attempt != attempt:
                    return False  # 已切换方式或取消的扫码任务失败时不再回写状态。
                code: str = Web.error_code(_e)
                if code == WebLoginError.FLOOD_WAIT:
                    state.flood_until = max(
                        state.flood_until,
                        time.monotonic() + max(1, getattr(_e, 'value', 60))
                    )
                state.error = code
                state.phase = WebLoginPhase.REQUIRED
                state.attempt = ''
                state.qr_svg = ''
                state.token = ''
                state.step += 1
                await self.terminate()
                return False

        if not await recreate():
            return
        while True:
            try:
                if state.attempt != attempt:
                    return  # 尝试已作废,不再写回二维码状态。
                state.token = getattr(qr_login, 'url', '')
                state.qr_svg = Web.make_qr_svg(state.token) if state.token else ''
                expires = getattr(qr_login.r, 'expires', None)
                state.expires = float(expires) if expires else time.time() + 35
                state.server_time = time.time()
                state.error = None
                state.phase = WebLoginPhase.QR
                state.step += 1
                if expires is None:  # LoginTokenMigrateTo无expires,使用固定超时避免库报错。
                    signed_in = await asyncio.wait_for(qr_login.wait(timeout=35), timeout=timeout)
                else:
                    signed_in = await asyncio.wait_for(qr_login.wait(), timeout=timeout)
                if state.attempt != attempt:
                    return  # 等待扫码期间尝试已作废,忽略过期扫码结果。
                if signed_in:
                    await self.inputs.put((WebLoginEvent.QR_RESULT, (attempt, signed_in), None))
                    return
            except asyncio.CancelledError:
                return
            except asyncio.TimeoutError:
                log.debug(_('Recreating QR code due to timeout'))
                if not await recreate():
                    return
            except AuthTokenExpired:
                log.debug(_('Recreating QR code due to auth token expiration'))
                if not await recreate():
                    return
            except Exception as e:  # noqa: BLE001.
                await self.inputs.put((WebLoginEvent.QR_FAILED, (attempt, e), None))
                return

    async def connect(self) -> None:
        """按实际连接状态建立连接,兼容重复connect异常。"""
        if self.client.is_connected:
            return
        try:
            await self.client.connect()
        except Exception as e:  # noqa: BLE001.
            if 'already connected' not in str(e).lower():
                raise

    async def terminate(self) -> None:
        """保存会话并断开连接,把客户端还原到start()可接管的干净状态。"""
        if not self.client.is_connected:
            return
        try:
            await self.client.storage.save()  # 落盘会话,确保重启后授权仍有效。
        except Exception:  # noqa: noqa.
            log.debug(_('Failed to save the session during web login.'))
        try:
            await self.client.disconnect()  # 停止session的收发与心跳worker。
        except Exception:  # noqa: noqa.
            log.debug(_('Failed to disconnect the client during web login.'))

    async def finish(self, user: pyrogram.types.User) -> None:
        """保存会话并放行主启动流程,初始化交由Client.start()统一完成。"""
        state = self.state
        await self.terminate()
        state.user = user
        state.account = {
            'id': str(user.id),
            'name': user.full_name or str(user.id)
        }
        state.phase = WebLoginPhase.CONNECTED
        state.error = None
        state.attempt = ''
        state.qr_svg = ''
        state.token = ''
        state.granted = True
        state.authorized = True
        state.done.set()
        account = state.account.get('name', _('Unknown'))
        log.info(_('Telegram login succeeded as "{account}".').format(account=account))
        console.log(_('🎉 Telegram login succeeded as "{account}".').format(account=account), style='#B1DB74')
