# coding=UTF-8
# Author:Gentlesprite
# Software:PyCharm
# File:base.py
from trmd.methods.web_handler.replace_body_tag import ReplaceBodyTag


class WebHandlerBase(ReplaceBodyTag):
    """处理网页面板的请求。"""
    server_version: str = 'TRMDWeb'
    remember_session: bool = False  # 本次响应是否需要下发Cookie。
    expire_session: bool = False  # 本次响应是否需要清除Cookie(退出登录)。
    first_login: bool = False  # 本次请求是否属于未携带有效Cookie的首次登录。
    # data-auth 表示已启用密码认证,前端据此显示"退出登录"入口。
    FIRST_LOGIN_BODY: bytes = b'<body data-auth="1" data-first-login="1" data-bot="__HAS_BOT__" data-storage="__HAS_STORAGE__">'  # 首次登录时写入首页的标记,供页面自动展示卡片。
    # 已设置账号密码时注入:首屏先隐藏页面内容,避免F5刷新时闪现一瞬间的已登录界面。
    LOGIN_BODY: bytes = b'<body data-auth="1" class="logged-out" data-bot="__HAS_BOT__" data-storage="__HAS_STORAGE__">'
    # Telegram已授权但面板会话已退出:首屏直接展示账号密码卡片,不进入Telegram登录覆盖层。
    PASSWORD_LOGIN_BODY: bytes = b'<body data-auth="1" class="logged-out" data-password-only="1" data-bot="__HAS_BOT__" data-storage="__HAS_STORAGE__">'
    VERSION_PLACEHOLDER: bytes = b'__VERSION__'  # 首页模板中的TRMD版本占位符,返回页面时替换为实际版本号。
    # 首页模板中的Pyrogram版本占位符,返回页面时替换为实际版本号。
    PYROGRAM_PLACEHOLDER: bytes = b'__PYROGRAM_VERSION__'
    HAS_BOT_PLACEHOLDER: bytes = b'__HAS_BOT__'  # 是否配置了机器人(bot_token),前端据此隐藏上传与监听侧边栏。
    HAS_STORAGE_PLACEHOLDER: bytes = b'__HAS_STORAGE__'  # 记录数据库是否可用,前端据此展示记录侧边栏。
    CONFIG_LOGIN_BODY: bytes = b'<body class="config-body logged-out">'  # 配置向导未登录时标记前端展示登录卡片。
