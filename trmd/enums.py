# coding=UTF-8
# Author:Gentlesprite
# Software:PyCharm
# Time:2024-7-2 00:59:00
# File:enums.py
import os
import re
import time
import asyncio
import ipaddress

import pyrogram

from dataclasses import (
    dataclass,
    field
)
from typing import (
    List,
    Union,
    Tuple,
    Optional
)

from trmd import log
from trmd.language import N_


class LinkType:
    SINGLE: str = 'single'
    GROUP: str = 'group'
    COMMENT: str = 'comment'
    TOPIC: str = 'topic'


@dataclass
class Link:
    # https://github.com/tangyoha/telegram_media_downloader/blob/master/utils/format.py#L14
    group_id: Union[str, int, None] = None
    post_id: Optional[int] = None
    comment_id: Optional[int] = None
    topic_id: Optional[int] = None


@dataclass
class KeywordFilter:
    keyword: dict = field(default_factory=dict)
    match_caption: bool = True
    match_file_name: bool = False
    case_sensitive: bool = False


@dataclass
class DateRangeFilter:
    start_date: Optional[float] = None
    end_date: Optional[float] = None
    adjust_step: int = 1
    start_date_snapshot: Optional[float] = None
    end_date_snapshot: Optional[float] = None


@dataclass
class DownloadTypeFilter:
    video: bool = True
    photo: bool = True
    document: bool = True
    audio: bool = True
    voice: bool = True
    animation: bool = True
    video_note: bool = True
    live_photo: bool = True


class DownloadType:
    VIDEO: str = 'video'
    PHOTO: str = 'photo'  # 无file_name属性。
    DOCUMENT: str = 'document'
    AUDIO: str = 'audio'
    VOICE: str = 'voice'  # 无file_name属性。
    ANIMATION: str = 'animation'
    VIDEO_NOTE: str = 'video_note'
    LIVE_PHOTO: str = 'live_photo'  # 无file_name属性。

    def __iter__(self):
        for key, value in vars(self.__class__).items():
            if not key.startswith('_') and not callable(value):  # 排除特殊方法和属性。
                yield value


class DownloadStatus:
    PENDING: str = 'pending'
    DOWNLOADING: str = 'downloading'
    SUCCESS: str = 'success'
    FAILURE: str = 'failure'
    SKIP: str = 'skip'
    RETRY: str = 'retry'
    CANCELLED: str = 'cancelled'


class UploadStatus:
    PENDING: str = 'pending'
    UPLOADING: str = 'uploading'
    SUCCESS: str = 'success'
    FAILURE: str = 'failure'
    SENT: str = 'sent'
    CANCELLED: str = 'cancelled'


class NoticeType:
    DOWNLOAD: str = 'download'  # 下载。
    UPLOAD: str = 'upload'  # 上传。
    FORWARD: str = 'forward'  # 转发。

    def __iter__(self):
        for key, value in vars(self.__class__).items():
            if not key.startswith('_') and not callable(value):  # 排除特殊方法和属性。
                yield value


class CalenderKeyboard:
    START_TIME_BUTTON: str = 'start time button'
    END_TIME_BUTTON: str = 'end time button'


class SaveDirectoryPrefix:
    CHAT_ID: str = '%CHAT_ID%'
    CHAT_NAME: str = '%CHAT_NAME%'
    MIME_TYPE: str = '%MIME_TYPE%'
    MESSAGE_ID: str = '%MESSAGE_ID%'
    MESSAGE_ID_WITH_ENTITIES: str = '%MESSAGE_ID_WITH_ENTITIES%'

    def __iter__(self):
        for key, value in vars(self.__class__).items():
            if not key.startswith('_') and not callable(value):  # 排除特殊方法和属性。
                yield value


class WebMeta:
    IP: str = 'IP'
    PORT: str = 'port'
    USERNAME: str = 'username'
    PASSWORD: str = 'password'
    COOKIE_NAME: str = 'TRMD_WEB_SESSION'
    DEFAULT_PORT: int = 2921
    BIND_IP: str = '0.0.0.0'
    PROTOCOL: str = 'http'
    CONFIG_FILE: str = 'config.html'
    INDEX_FILE: str = 'index.html'
    LOGIN_FILE: str = 'login.html'
    BODY_TAG_PATTERN: bytes = rb'<body\b[^>]*>'
    REMEMBER_COOKIE_MAX_AGE: int = 30 * 24 * 3600


class WebConfigSaveResult:
    """配置向导保存结果。"""
    SAVED: str = 'saved'
    CLOSED: str = 'closed'
    FAILED: str = 'failed'


class WebLoginPhase:
    """网页登录的阶段。"""
    CHECKING: str = 'checking'
    REQUIRED: str = 'required'
    STARTING: str = 'starting'
    QR: str = 'qr'
    CODE: str = 'code'
    PASSWORD: str = 'password'
    CONNECTED: str = 'connected'
    UNAVAILABLE: str = 'unavailable'
    BUSY: str = 'busy'
    CANCELLING: str = 'cancelling'
    SETUP: str = 'setup'
    SAVING: str = 'saving'


class WebLoginMethod:
    """网页登录的方式。"""
    QR: str = 'qr'
    PHONE: str = 'phone'


class WebLoginAction:
    """网页登录的动作。"""
    START: str = 'start'
    CODE: str = 'code'
    MODE: str = 'mode'
    RESEND: str = 'resend'
    PASSWORD: str = 'password'
    CANCEL: str = 'cancel'
    RETRY: str = 'retry'


class WebLoginEvent:
    """网页登录状态机内部事件。"""
    QR_RESULT: str = 'qr_result'
    QR_FAILED: str = 'qr_failed'
    RETRY: str = 'retry'


class WebLoginError:
    """网页登录返回给前端的错误码。"""
    PHONE_INVALID: str = 'phone_invalid'
    CODE_INVALID: str = 'code_invalid'
    CODE_EXPIRED: str = 'code_expired'
    PASSWORD_INVALID: str = 'password_invalid'
    BAD_REQUEST: str = 'bad_request'
    FLOOD_WAIT: str = 'flood_wait'
    LOGIN_TIMEOUT: str = 'login_timeout'
    NETWORK_ERROR: str = 'network_error'
    STALE_ATTEMPT: str = 'stale_attempt'
    LOGIN_BUSY: str = 'login_busy'
    NOT_READY: str = 'not_ready'
    SIGNUP_UNSUPPORTED: str = 'signup_unsupported'
    QR_EXPIRED: str = 'qr_expired'
    QR_FAILED: str = 'qr_failed'
    RESEND_UNAVAILABLE: str = 'resend_unavailable'
    LOGIN_FAILED: str = 'login_failed'
    TELEGRAM_UNAUTHORIZED: str = 'telegram_unauthorized'


class WebLoginKey:
    """网页登录状态快照的字段名。"""
    PHASE: str = 'phase'
    SERVER_TIME: str = 'serverTime'
    ERROR: str = 'error'
    ACCOUNT: str = 'account'
    ATTEMPT: str = 'attempt'
    STEP: str = 'step'
    MODE: str = 'mode'
    QR_SVG: str = 'qrSvg'
    TOKEN: str = 'token'
    EXPIRES: str = 'expires'
    CHANNEL: str = 'channel'
    LENGTH: str = 'length'
    RESEND_AT: str = 'resendAt'
    PASSWORD_HINT: str = 'passwordHint'
    RETRY_AFTER: str = 'retryAfter'
    PHONE_AFTER: str = 'phoneAfter'
    PASSWORD_REQUIRED: str = 'passwordRequired'


@dataclass
class WebLoginState:
    """网页登录的全部可变状态,收敛在单一数据类中。"""
    phase: str = WebLoginPhase.CHECKING
    error: Union[str, None] = None
    account: Union[dict, None] = None
    user: Union[pyrogram.types.User, None] = None
    attempt: str = ''
    step: int = 0
    mode: str = WebLoginMethod.QR
    qr_svg: str = ''
    token: str = ''
    expires: float = 0.0
    server_time: float = 0.0
    phone: str = ''
    phone_code_hash: str = ''
    channel: str = ''
    length: Union[int, None] = None
    resend_at: Union[float, None] = None
    password_hint: str = ''
    flood_until: float = 0.0
    next_phone: float = 0.0
    touched: float = field(default_factory=time.monotonic)
    granted: bool = False
    authorized: bool = False
    fatal: Union[BaseException, None] = None  # 需向外抛给主流程的致命异常(如多开导致的OperationalError)。
    done: asyncio.Event = field(default_factory=asyncio.Event)


class ConnectionState:
    CONNECTED: str = 'connected'
    CONNECTING: str = 'connecting'


class WaitingKind:
    NONE: str = 'none'
    RECONNECT: str = 'reconnect'
    FLOOD: str = 'flood'


class Issues:
    PROXY_CONFIG_TIP = N_(
        '🛡️ [#79FCD4]Proxy setup guide[/#79FCD4] [#FF79D4]Visit:[/#FF79D4]\n🌐 [link=https://gentlesprite.github.io/Telegram_Restricted_Media_Downloader/guide/Q%26A/#issue-14-error-0-keyerror-0-or-pyrogramconnectionconnectionconnect68-unable-to-connect-due-to-network-issuesconnection-timed-out-or-error-richrun1504-error-on-login-reason]https://gentlesprite.github.io/Telegram_Restricted_Media_Downloader/guide/Q%26A/#issue-14-error-0-keyerror-0-or-pyrogramconnectionconnectionconnect68-unable-to-connect-due-to-network-issuesconnection-timed-out-or-error-richrun1504-error-on-login-reason[/link]')
    DOCKER_HOST_IP_TIP = N_(
        '🐳 In a Docker environment, the IP in the link is the container IP, not the host IP. Please access it using the host IP and port.')
    MULTI_SESSION_TIP = N_(
        '🔧 [#FF79D4]Solution[/#FF79D4] [#FCFF79](choose one):[/#FCFF79]\n[#D4FC79]1. Close redundant instances.[/#D4FC79]\n[#D4FC79]2. Use[/#D4FC79] "[#79FCD4]{executable} --session SESSION[/#79FCD4]" [#D4FC79]to specify a new SESSION location and retry[/#D4FC79] ([#FFB579]replace SESSION with the actual path[/#FFB579]).')
    UPDATE_PACKAGE_TIP = N_(
        '❌ [#FF7979]Detected that ({package_name}) version {current_version} does not match the required version {require_version}[/#FF7979][#FCFF79], which may cause compatibility issues and abnormal behavior.[/#FCFF79]\n⚖️ [#D4FC79]Please use[/#D4FC79] [#79FCD4]{command}[/#79FCD4] [#D4FC79]to upgrade or downgrade to the required version {require_version} and retry[/#D4FC79][#D4FC79].[/#D4FC79]')

    def __iter__(self):
        for key, value in vars(self.__class__).items():
            if not key.startswith('_') and not callable(value):  # 排除特殊方法和属性。
                yield value


class Extension:
    PHOTO = {
        'image/avif': 'avif',
        'image/bmp': 'bmp',
        'image/gif': 'gif',
        'image/ief': 'ief',
        'image/jpg': 'jpg',
        'image/jpeg': 'jpeg',
        'image/heic': 'heic',
        'image/heif': 'heif',
        'image/png': 'png',
        'image/svg+xml': 'svg',
        'image/tiff': 'tif',
        'image/vnd.microsoft.icon': 'ico',
        'image/x-cmu-raster': 'ras',
        'image/x-portable-anymap': 'pnm',
        'image/x-portable-bitmap': 'pbm',
        'image/x-portable-graymap': 'pgm',
        'image/x-portable-pixmap': 'ppm',
        'image/x-rgb': 'rgb',
        'image/x-xbitmap': 'xbm',
        'image/x-xpixmap': 'xpm',
        'image/x-xwindowdump': 'xwd'
    }
    VIDEO = {
        'video/mp4': 'mp4',
        'video/mpeg': 'mpg',
        'video/quicktime': 'qt',
        'video/webm': 'webm',
        'video/x-msvideo': 'avi',
        'video/x-sgi-movie': 'movie',
        'video/x-matroska': 'mkv'
    }
    REVERSE = {
        'avif': 'image/avif',
        'bmp': 'image/bmp',
        'gif': 'image/gif',
        'ief': 'image/ief',
        'jpg': 'image/jpg',
        'jpeg': 'image/jpeg',
        'heic': 'image/heic',
        'heif': 'image/heif',
        'png': 'image/png',
        'svg': 'image/svg+xml',
        'tif': 'image/tiff',
        'ico': 'image/vnd.microsoft.icon',
        'ras': 'image/x-cmu-raster',
        'pnm': 'image/x-portable-anymap',
        'pbm': 'image/x-portable-bitmap',
        'pgm': 'image/x-portable-graymap',
        'ppm': 'image/x-portable-pixmap',
        'rgb': 'image/x-rgb',
        'xbm': 'image/x-xbitmap',
        'xpm': 'image/x-xpixmap',
        'xwd': 'image/x-xwindowdump',
        'video/mp4': 'mp4',
        'video/mpeg': 'mpg',
        'video/quicktime': 'qt',
        'video/webm': 'webm',
        'video/x-msvideo': 'avi',
        'video/x-sgi-movie': 'movie',
        'video/x-matroska': 'mkv'
    }


class GradientColor:
    # 生成渐变色:https://photokit.com/colors/color-gradient/?lang=zh
    BLUE2PURPLE_14 = [
        '#0ebeff',
        '#21b4f9',
        '#33abf3',
        '#46a1ed',
        '#5898e8',
        '#6b8ee2',
        '#7d85dc',
        '#907bd6',
        '#a272d0',
        '#b568ca',
        '#c75fc5',
        '#da55bf',
        '#ec4cb9',
        '#ff42b3'
    ]
    GREEN2PINK_11 = [
        '#00ff40',
        '#14f54c',
        '#29eb58',
        '#3de064',
        '#52d670',
        '#66cc7c',
        '#7ac288',
        '#8fb894',
        '#a3ada0',
        '#b8a3ac',
        '#cc99b8'
    ]
    GREEN2BLUE_10 = [
        '#84fab0',
        '#85f6b8',
        '#86f1bf',
        '#88edc7',
        '#89e9ce',
        '#8ae4d6',
        '#8be0dd',
        '#8ddce5',
        '#8ed7ec',
        '#8fd3f4'
    ]
    YELLOW2GREEN_10 = [
        '#d4fc79',
        '#cdfa7d',
        '#c6f782',
        '#bff586',
        '#b8f28b',
        '#b2f08f',
        '#abed94',
        '#a4eb98',
        '#9de89d',
        '#96e6a1'
    ]
    ORANGE2YELLOW_15 = [
        '#f08a5d',
        '#f1915e',
        '#f1985f',
        '#f29f60',
        '#f3a660',
        '#f3ad61',
        '#f4b462',
        '#f5bc63',
        '#f5c364',
        '#f6ca65',
        '#f6d166',
        '#f7d866',
        '#f8df67',
        '#f8e668',
        '#f9ed69'
    ]
    NEW_LIFE = [
        '#43e97b',
        '#42eb85',
        '#41ed8f',
        '#3fee9a',
        '#3ef0a4',
        '#3df2ae',
        '#3cf4b8',
        '#3af5c3',
        '#39f7cd',
        '#38f9d7'
    ]
    RED_GRADIENT_15 = [
        '#ff0000',
        '#ff0011',
        '#ff0021',
        '#ff0032',
        '#ff0043',
        '#ff0053',
        '#ff0064',
        '#ff0075',
        '#ff0085',
        '#ff0096',
        '#ff1a9e',
        '#ff33a6',
        '#ff4db0',
        '#ff66b8',
        '#ff80c2'
    ]

    @staticmethod
    def __extend_gradient_colors(colors: list, target_length: int) -> list:
        extended_colors = colors[:]
        while len(extended_colors) < target_length:
            # 添加原列表（除最后一个元素外）的逆序
            extended_colors.extend(colors[-2::-1])
            # 如果仍然不够长，继续添加正序部分
            if len(extended_colors) < target_length:
                extended_colors.extend(colors[:-1])
        return extended_colors[:target_length]

    @staticmethod
    def gen_gradient_text(text: str, gradient_color: list) -> str:
        """当渐变色列表小于文字长度时,翻转并扩展当前列表。"""
        text_lst: list = [i for i in text]
        text_lst_len: int = len(text_lst)
        gradient_color_len: int = len(gradient_color)
        if text_lst_len > gradient_color_len:
            # 扩展颜色列表以适应文本长度
            gradient_color = GradientColor.__extend_gradient_colors(gradient_color, text_lst_len)
        result: str = ''
        for i in range(text_lst_len):
            result += f'[{gradient_color[i]}]{text_lst[i]}[/{gradient_color[i]}]'
        return result

    @staticmethod
    def __hex_to_rgb(hex_color: str) -> tuple:
        """将十六进制颜色值转换为RGB元组。"""
        hex_color = hex_color.lstrip('#')
        return tuple(int(hex_color[i:i + 2], 16) for i in (0, 2, 4))

    @staticmethod
    def __rgb_to_hex(r: int, g: int, b: int) -> str:
        """将RGB元组转换为十六进制颜色值。"""
        return f"#{r:02x}{g:02x}{b:02x}"

    @staticmethod
    def generate_gradient(start_color: str, end_color: str, steps: int) -> list:
        """根据起始和结束颜色生成颜色渐变列表。"""
        steps = 2 if steps <= 1 else steps
        # 转换起始和结束颜色为RGB
        start_rgb = GradientColor.__hex_to_rgb(start_color)
        end_rgb = GradientColor.__hex_to_rgb(end_color)
        # 生成渐变色列表
        gradient_color: list = []
        for i in range(steps):
            r = int(start_rgb[0] + (end_rgb[0] - start_rgb[0]) * i / (steps - 1))
            g = int(start_rgb[1] + (end_rgb[1] - start_rgb[1]) * i / (steps - 1))
            b = int(start_rgb[2] + (end_rgb[2] - start_rgb[2]) * i / (steps - 1))
            gradient_color.append(GradientColor.__rgb_to_hex(r, g, b))

        return gradient_color


class Banner:
    A = r'''
       ______           __  __                     _ __          
      / ____/__  ____  / /_/ /__  _________  _____(_) /____      
     / / __/ _ \/ __ \/ __/ / _ \/ ___/ __ \/ ___/ / __/ _ \     
    / /_/ /  __/ / / / /_/ /  __(__  ) /_/ / /  / / /_/  __/     
    \____/\___/_/ /_/\__/_/\___/____/ .___/_/  /_/\__/\___/      
                                   /_/                           
        '''
    B = r'''
    ╔═╗┌─┐┌┐┌┌┬┐┬  ┌─┐┌─┐┌─┐┬─┐┬┌┬┐┌─┐  
    ║ ╦├┤ │││ │ │  ├┤ └─┐├─┘├┬┘│ │ ├┤   
    ╚═╝└─┘┘└┘ ┴ ┴─┘└─┘└─┘┴  ┴└─┴ ┴ └─┘  
        '''
    C = r'''
     ██████╗ ███████╗███╗   ██╗████████╗██╗     ███████╗███████╗██████╗ ██████╗ ██╗████████╗███████╗    
    ██╔════╝ ██╔════╝████╗  ██║╚══██╔══╝██║     ██╔════╝██╔════╝██╔══██╗██╔══██╗██║╚══██╔══╝██╔════╝    
    ██║  ███╗█████╗  ██╔██╗ ██║   ██║   ██║     █████╗  ███████╗██████╔╝██████╔╝██║   ██║   █████╗      
    ██║   ██║██╔══╝  ██║╚██╗██║   ██║   ██║     ██╔══╝  ╚════██║██╔═══╝ ██╔══██╗██║   ██║   ██╔══╝      
    ╚██████╔╝███████╗██║ ╚████║   ██║   ███████╗███████╗███████║██║     ██║  ██║██║   ██║   ███████╗    
     ╚═════╝ ╚══════╝╚═╝  ╚═══╝   ╚═╝   ╚══════╝╚══════╝╚══════╝╚═╝     ╚═╝  ╚═╝╚═╝   ╚═╝   ╚══════╝           
            '''
    D = r'''                                                                          
                                            ,,                                       ,,                    
      .g8"""bgd                      mm   `7MM                                       db   mm               
    .dP'     `M                      MM     MM                                            MM               
    dM'       `   .gP"Ya `7MMpMMMb.mmMMmm   MM  .gP"Ya  ,pP"Ybd `7MMpdMAo.`7Mb,od8 `7MM mmMMmm .gP"Ya      
    MM           ,M'   Yb  MM    MM  MM     MM ,M'   Yb 8I   `"   MM   `Wb  MM' "'   MM   MM  ,M'   Yb     
    MM.    `7MMF'8M""""""  MM    MM  MM     MM 8M"""""" `YMMMa.   MM    M8  MM       MM   MM  8M""""""     
    `Mb.     MM  YM.    ,  MM    MM  MM     MM YM.    , L.   I8   MM   ,AP  MM       MM   MM  YM.    ,     
      `"bmmmdPY   `Mbmmd'.JMML  JMML.`Mbmo.JMML.`Mbmmd' M9mmmP'   MMbmmd' .JMML.   .JMML. `Mbmo`Mbmmd'     
                                                                  MM                                       
                                                                .JMML.                                     
        '''
    TRMD = r'''
    ████████╗██████╗ ███╗   ███╗██████╗ 
    ╚══██╔══╝██╔══██╗████╗ ████║██╔══██╗
       ██║   ██████╔╝██╔████╔██║██║  ██║
       ██║   ██╔══██╗██║╚██╔╝██║██║  ██║
       ██║   ██║  ██║██║ ╚═╝ ██║██████╔╝
       ╚═╝   ╚═╝  ╚═╝╚═╝     ╚═╝╚═════╝
    '''


class Validator:

    @staticmethod
    def is_contain_chinese(text: str) -> bool:
        for ch in text:
            if u'\u4e00' <= ch <= u'\u9fff':
                log.warning(_('If download fails, try not using a Chinese path.'))
                return True
        return False

    @staticmethod
    def is_valid_api_id(api_id: str, valid_length: int = 32) -> bool:
        try:
            if len(api_id) < valid_length:
                if api_id.isdigit():
                    return True
                else:
                    log.info(_('Unexpected parameter "{api_id}", not a pure number.').format(
                        api_id=api_id
                    ))
                    return False
            else:
                log.info(
                    _('Unexpected parameter "{api_id}" may be api_hash.').format(
                        api_id=api_id
                    ))
                return False
        except (AttributeError, TypeError):
            log.error(_('When manually editing config.yaml, api_id must be quoted.'))
            return False

    @staticmethod
    def is_valid_api_hash(api_hash: str, valid_length: int = 32) -> bool:
        return len(str(api_hash)) == valid_length

    @staticmethod
    def is_valid_bot_token(bot_token: str, valid_format: str = ':') -> bool:
        if valid_format in bot_token:
            p = bot_token.split(valid_format)
            if len(p) == 2 and all(p):
                return True
        return False

    @staticmethod
    def is_valid_links_file(file_path: str, valid_format: str = '.txt', create: bool = False) -> bool:
        file_path = os.path.normpath(file_path)
        if not file_path.endswith(valid_format):
            return False
        if create and not os.path.isfile(file_path):
            try:
                with open(file=file_path, mode='w', encoding='UTF-8'):
                    pass
            except OSError:
                return False
        return os.path.isfile(file_path)

    @staticmethod
    def is_valid_save_directory(save_directory: str) -> bool:
        for placeholder in SaveDirectoryPrefix():
            if placeholder in save_directory:
                save_directory = save_directory.replace(placeholder, '')
        if not save_directory or not save_directory.strip():
            return False
        save_directory = os.path.normpath(save_directory)
        if os.path.isfile(save_directory):
            return False
        if not os.path.exists(save_directory):
            try:
                os.makedirs(save_directory, exist_ok=True)
                return os.path.isdir(save_directory)
            except OSError:
                return False
        return os.path.isdir(save_directory)

    @staticmethod
    def is_valid_number(max_tasks: int) -> bool:
        try:
            return int(max_tasks) > 0
        except ValueError:
            return False
        except Exception as e:
            log.error(_('Unexpected error due to "{error}"').format(error=e))
            return False

    @staticmethod
    def is_valid_enable_proxy(enable_proxy: Union[str, bool]) -> bool:
        if enable_proxy in ('y', 'n'):
            return True
        return False

    @staticmethod
    def is_valid_scheme(scheme: str, valid_format: list) -> bool:
        return scheme in valid_format

    @staticmethod
    def is_valid_hostname(hostname: str) -> bool:
        return isinstance(ipaddress.ip_address(hostname), ipaddress.IPv4Address)

    @staticmethod
    def is_valid_port(port: int) -> bool:
        try:
            return 0 < int(port) <= 65535
        except ValueError:  # 处理非整数字符串的情况
            return False
        except TypeError:  # 处理传入非数字类型的情况
            return False
        except Exception as e:
            log.error(_('Unexpected error due to "{error}"').format(error=e))
            return False

    @staticmethod
    def is_valid_download_type(dtype: list) -> bool:
        try:
            if isinstance(dtype, list):
                support_dtype: list = [__ for __ in DownloadType()]
                valid_dtype = []
                for i in dtype:
                    if i in support_dtype:
                        valid_dtype.append(i)
                    else:
                        log.warning(_('"{dtype}" is not a supported download type, removed.').format(dtype=i))
                dtype[:] = valid_dtype
                return bool(dtype)
            return False
        except Exception as e:
            log.error(_('Unexpected error due to "{error}"').format(error=e))
            return False


class ProcessConfig:
    @staticmethod
    def __parse_proxy_url(proxy_url: str) -> Optional[dict]:
        """解析代理URL字符串。"""
        try:
            if not proxy_url:
                return None

            # 正则表达式匹配代理URL，支持以下格式：
            # - http://username:password@host:port
            # - https://host:port
            # - socks4://host:port
            # - socks5://host:port
            # - host:port (无协议前缀)
            # - 支持URL末尾有/的情况，如 http://127.0.0.1:10808/
            pattern = r'^(?:(https?|socks[45][ah]?)://)?(?:[^@]*@)?([^:]+):(\d+)/+$'
            match = re.match(pattern, proxy_url.lower())

            if not match:
                return None

            scheme = match.group(1)
            hostname = match.group(2)
            port = match.group(3)

            # 如果没有scheme，默认为http。
            if not scheme:
                scheme = 'http'
            # socks4a和socks5h统一为socks4和socks5。
            elif scheme in ('socks4a', 'socks5h'):
                scheme = scheme[:-1]

            # 验证端口号有效性。
            try:
                port = int(port)
            except ValueError:
                return None

            if not (0 <= port <= 65535):
                return None

            return {
                'scheme': scheme,
                'hostname': hostname,
                'port': port
            }
        except Exception:  # noqa.
            return None

    @staticmethod
    def get_unix_proxy() -> Optional[dict]:
        """从环境变量获取 Unix/Linux/macOS 代理设置。"""
        env_vars = ['http_proxy', 'HTTP_PROXY', 'https_proxy', 'HTTPS_PROXY', 'all_proxy', 'ALL_PROXY']

        for var in env_vars:
            proxy_url = os.environ.get(var)
            if proxy_url:
                proxy_info = ProcessConfig.__parse_proxy_url(proxy_url)
                if proxy_info:
                    return proxy_info

        return None

    @staticmethod
    def get_windows_proxy() -> Optional[dict]:
        """从 Windows 注册表获取代理设置。"""
        try:
            import winreg
            with winreg.OpenKey(
                    winreg.HKEY_CURRENT_USER,
                    r'Software\Microsoft\Windows\CurrentVersion\Internet Settings'
            ) as key:
                proxy_enable, __ = winreg.QueryValueEx(key, 'ProxyEnable')
                if not proxy_enable:
                    return None

                proxy_server, __ = winreg.QueryValueEx(key, 'ProxyServer')
                if not proxy_server:
                    return None

                # 使用正则表达式解析代理服务器字符串。
                # 格式可能是: "http=127.0.0.1:7890;https=127.0.0.1:7890;socks=127.0.0.1:1080"。
                # 或者是: "127.0.0.1:7890"。
                proxy_info = {}
                pattern = r'(\w+)=([^;]+)'
                matches = re.findall(pattern, proxy_server)

                if matches:
                    for proto, addr in matches:
                        proxy_info[proto.lower()] = addr
                else:
                    # 如果没有协议前缀，则整个字符串就是代理地址。
                    proxy_info['http'] = proxy_server

                # 优先级：http > https > socks。
                proxy_addr = proxy_info.get('http') or proxy_info.get('https') or proxy_info.get('socks')

                if not proxy_addr:
                    return None

                # 使用正则表达式解析地址和端口。
                addr_pattern = r'^([^:]+):(\d+)$'
                addr_match = re.match(addr_pattern, proxy_addr)

                if not addr_match:
                    return None

                hostname = addr_match.group(1)
                try:
                    port = int(addr_match.group(2))
                except ValueError:
                    return None

                # 判断协议类型。
                scheme = 'http'
                if 'socks5' in proxy_server.lower():
                    scheme = 'socks5'
                elif 'socks4' in proxy_server.lower():
                    scheme = 'socks4'
                elif 'socks=' in proxy_server.lower():
                    # 如果只有socks=没有数字，默认socks5
                    scheme = 'socks5'

                if not (0 <= port <= 65535):
                    return None

                return {
                    'scheme': scheme,
                    'hostname': hostname,
                    'port': port
                }

        except (WindowsError, OSError, ValueError):
            return None

    @staticmethod
    def set_dtype(_dtype: list) -> list:
        record_dtype: list = []
        support_dtype: list = [__ for __ in DownloadType()]
        for i in _dtype:
            if i in support_dtype:
                record_dtype.append(i)
        return record_dtype

    @staticmethod
    def get_dtype(download_dtype: list) -> dict:
        """获取所需下载文件的类型。"""
        meta: dict = {}
        support_dtype: list = [__ for __ in DownloadType()]
        for dtype in download_dtype:
            meta[dtype] = True if dtype in support_dtype else False
        return meta


class BotCommandText:
    HELP: tuple = ('help', N_('Show available commands.\n`/help`'))
    DOWNLOAD: tuple = (
        'download',
        N_('Assign a new download task (see the manual for multiple usages).\n`/download https://t.me/x/x start_id end_id`'))
    TABLE: tuple = ('table', N_('View or export current download and upload statistics.\n`/table`'))
    FORWARD: tuple = ('forward',
                      N_('Forward from channel A to channel B, start ID and end ID.\n`/forward https://t.me/A https://t.me/B 1 100`'))
    EXIT: tuple = ('exit', N_('Exit the software.\n`/exit`'))
    LISTEN_DOWNLOAD: tuple = ('listen_download',
                              N_('Listen to the latest messages (any message) of the specified channel for downloading.\n`/listen_download https://t.me/A https://t.me/B https://t.me/n`'))
    LISTEN_FORWARD: tuple = (
        'listen_forward',
        N_('Listen to the latest messages (any message) of the specified channel for forwarding.\n`/listen_forward origin_channel target_channel`'))
    LISTEN_INFO: tuple = ('listen_info', N_('View created listen information.\n`/listen_info`'))
    UPLOAD: tuple = ('upload', N_('Upload a local file to the specified channel.\n`/upload local_file target_channel`'))
    UPLOAD_R: tuple = ('upload_r',
                       N_('Recursively upload a folder (including subfolders) to the specified channel.\n`/upload_r local_folder target_channel`'))
    DOWNLOAD_CHAT: tuple = ('download_chat',
                            N_('Get all content of the specified channel (supports custom filtering).\n`/download_chat channel_link`'))
    AUTH: tuple = ('auth',
                   N_('Add/remove/view users authorized to use the bot, supporting user ID or @username.\n`/auth` or `/auth 1234567890` or `/auth @username`'))

    @staticmethod
    def with_description(text: tuple) -> str:
        return f'/{text[0]} - {_(text[1])}'

    def __iter__(self):
        for key, value in vars(self.__class__).items():
            if not key.startswith('_') and not callable(value):  # 排除特殊方法和属性。
                yield value

    @staticmethod
    def commands() -> List[str]:
        return [i[0] for i in BotCommandText()]

    @staticmethod
    def commands_with_prefix() -> List[str]:
        return [f'/{i}' for i in BotCommandText.commands()]


class BotCallbackText:
    NULL: str = 'null'
    PAY: str = 'pay'
    LINK_TABLE: str = 'link_table'
    COUNT_TABLE: str = 'count_table'
    UPLOAD_TABLE: str = 'upload_table'
    BACK_HELP: str = 'back_help'
    BACK_TABLE: str = 'back_table'
    NOTICE: str = 'notice'
    DOWNLOAD: str = 'download'
    DOWNLOAD_UPLOAD: str = 'download_upload'
    REMOVE_LISTEN_DOWNLOAD: str = 'rld'
    REMOVE_LISTEN_FORWARD: str = 'rlf'
    REMOVE_AUTH_USER: str = 'remove_auth'
    LOOKUP_LISTEN_INFO: str = 'lookup_listen_info'
    LOOKUP_AUTH_INFO: str = 'lookup_auth_info'
    AUTH: str = 'auth'
    CANCEL_AUTH_INPUT: str = 'cancel_auth_input'
    EXPORT_LINK_TABLE: str = 'export_link_table'
    EXPORT_COUNT_TABLE: str = 'export_count_table'
    EXPORT_UPLOAD_TABLE: str = 'export_upload_table'
    TOGGLE_LINK_TABLE: str = 'toggle_link_table'
    TOGGLE_COUNT_TABLE: str = 'toggle_count_table'
    TOGGLE_UPLOAD_TABLE: str = 'toggle_upload_table'
    TOGGLE_FORWARD_VIDEO: str = 'toggle_forward_video'
    TOGGLE_FORWARD_PHOTO: str = 'toggle_forward_photo'
    TOGGLE_FORWARD_AUDIO: str = 'toggle_forward_audio'
    TOGGLE_FORWARD_VOICE: str = 'toggle_forward_voice'
    TOGGLE_FORWARD_ANIMATION: str = 'toggle_forward_animation'
    TOGGLE_FORWARD_DOCUMENT: str = 'toggle_forward_document'
    TOGGLE_FORWARD_TEXT: str = 'toggle_forward_text'
    TOGGLE_FORWARD_VIDEO_NOTE: str = 'toggle_forward_video_note'
    TOGGLE_FORWARD_LIVE_PHOTO: str = 'toggle_forward_live_photo'
    TOGGLE_DOWNLOAD_VIDEO: str = 'toggle_download_video'
    TOGGLE_DOWNLOAD_PHOTO: str = 'toggle_download_photo'
    TOGGLE_DOWNLOAD_AUDIO: str = 'toggle_download_audio'
    TOGGLE_DOWNLOAD_VOICE: str = 'toggle_download_voice'
    TOGGLE_DOWNLOAD_ANIMATION: str = 'toggle_download_animation'
    TOGGLE_DOWNLOAD_DOCUMENT: str = 'toggle_download_document'
    TOGGLE_DOWNLOAD_VIDEO_NOTE: str = 'toggle_download_video_note'
    TOGGLE_DOWNLOAD_LIVE_PHOTO: str = 'toggle_download_live_photo'
    EXPORT_TABLE: str = 'export_table'
    SHUTDOWN: str = 'shutdown'
    SETTING: str = 'setting'
    UPLOAD_SETTING: str = 'upload_setting'
    DOWNLOAD_SETTING: str = 'download_setting'
    FORWARD_SETTING: str = 'forward_setting'
    UPLOAD_DOWNLOAD: str = 'upload_download'
    UPLOAD_DOWNLOAD_DELETE: str = 'upload_download_delete'
    DOWNLOAD_CHAT_ID: str = 'download_chat_id'
    DOWNLOAD_CHAT_ID_CANCEL: str = 'download_chat_id_cancel'
    DOWNLOAD_CHAT_FILTER: str = 'download_chat_filter'
    DOWNLOAD_CHAT_DATE_FILTER: str = 'download_chat_date_filter'
    CANCEL_AND_RETURN: str = 'cancel_and_return'
    DOWNLOAD_CHAT_DTYPE_FILTER: str = 'download_chat_dtype_filter'
    DOWNLOAD_CHAT_KEYWORD_FILTER: str = 'download_chat_keyword_filter'
    DOWNLOAD_CHAT_TOPIC_FILTER: str = 'download_chat_topic_filter'
    TOPIC_ENABLE_ALL: str = 'topic_enable_all'
    TOPIC_DISABLE_ALL: str = 'topic_disable_all'
    TOGGLE_DOWNLOAD_CHAT_DTYPE_VIDEO: str = 'toggle_download_chat_video'
    TOGGLE_DOWNLOAD_CHAT_DTYPE_PHOTO: str = 'toggle_download_chat_photo'
    TOGGLE_DOWNLOAD_CHAT_DTYPE_AUDIO: str = 'toggle_download_chat_audio'
    TOGGLE_DOWNLOAD_CHAT_DTYPE_VOICE: str = 'toggle_download_chat_voice'
    TOGGLE_DOWNLOAD_CHAT_DTYPE_ANIMATION: str = 'toggle_download_chat_animation'
    TOGGLE_DOWNLOAD_CHAT_DTYPE_DOCUMENT: str = 'toggle_download_chat_document'
    TOGGLE_DOWNLOAD_CHAT_DTYPE_VIDEO_NOTE: str = 'toggle_download_chat_video_note'
    TOGGLE_DOWNLOAD_CHAT_DTYPE_LIVE_PHOTO: str = 'toggle_download_chat_live_photo'
    TOGGLE_DOWNLOAD_CHAT_COMMENT: str = 'toggle_download_chat_comment'
    TOGGLE_MATCH_FILE_NAME: str = 'toggle_match_file_name'
    TOGGLE_CASE_SENSITIVE: str = 'toggle_case_sensitive'
    TOGGLE_MATCH_CAPTION: str = 'toggle_match_caption'
    CALENDAR_CONFIRM: str = 'calendar_confirm'
    FILTER_START_DATE: str = 'filter_start_date'
    FILTER_END_DATE: str = 'filter_end_date'
    DROP_KEYWORD: str = 'drop_keyword'
    IGNORE_KEYWORD: str = 'ignore_keyword'
    CONFIRM_KEYWORD: str = 'confirm_keyword'
    CANCEL_KEYWORD_INPUT: str = 'cancel_keyword_input'
    COMMAND_DOWNLOAD: str = 'cmd_download'
    COMMAND_UPLOAD: str = 'cmd_upload'
    COMMAND_UPLOAD_R: str = 'cmd_upload_r'
    COMMAND_DOWNLOAD_CHAT: str = 'cmd_download_chat'
    COMMAND_FORWARD: str = 'cmd_forward'
    MENU_DOWNLOAD: str = 'menu_download'
    MENU_LISTEN: str = 'menu_listen'
    MENU_UPLOAD: str = 'menu_upload'
    MENU_AUTH: str = 'menu_auth'
    VIEW_AUTH_LIST: str = 'view_auth_list'
    MENU_BACK: str = 'menu_back'
    LISTEN_DOWNLOAD_BTN: str = 'cmd_listen_download'
    LISTEN_FORWARD_BTN: str = 'cmd_listen_forward'

    def __iter__(self):
        for key, value in vars(self.__class__).items():
            if not key.startswith('__') and not callable(value):  # 排除特殊方法和属性。
                yield value


class BotCallbackPrefix:
    """回调数据的固定前缀,其后拼接动态参数(日期、年份、关键词等)。

    与BotCallbackText的区别在于这些值只做前缀匹配,实际回调数据还会追加参数,
    压缩回调数据时同样以此为准,避免出现两处硬编码不一致。
    """
    TIME_INC: str = 'time_inc_'
    TIME_DEC: str = 'time_dec_'
    SET_TIME: str = 'set_time_'
    SET_SPECIFIC_TIME: str = 'set_specific_time_'
    ADJUST_STEP: str = 'adjust_step_'
    SELECT_YEAR: str = 'select_year_'
    SET_YEAR: str = 'set_year_'
    SELECT_MONTH: str = 'select_month_'
    SET_MONTH: str = 'set_month_'
    DROP_KEYWORD: str = 'drop_keyword_'
    IGNORE_KEYWORD: str = 'ignore_keyword'
    TOGGLE_TOPIC: str = 'toggle_topic_'
    TOPIC_PAGE: str = 'topic_page_'
    TOPIC_RANGE: str = 'topic_range_'

    def __iter__(self):
        for key, value in vars(self.__class__).items():
            if not key.startswith('__') and not callable(value):  # 排除特殊方法和属性。
                yield value


class Emoji:
    SEARCH: Tuple[str, str] = ('🔎', '🔍')
    HOURGLASS: Tuple[str, str] = ('⏳', '⌛')


class BotStepKeyword:
    LINK: str = 'link'
    PATH: str = 'path'
    TARGET: str = 'target'
    ORIGIN: str = 'origin'
    START_ID: str = 'start_id'
    END_ID: str = 'end_id'


class BotStepText:
    DOWNLOAD_LINK: tuple = (BotStepKeyword.LINK, N_('⬇️Please send the link to download'))
    DOWNLOAD_CHAT_LINK: tuple = (BotStepKeyword.LINK, N_('💬Please send the channel link to download'))
    UPLOAD_PATH: tuple = (BotStepKeyword.PATH, N_('📤Please send the local file path to upload'))
    UPLOAD_TARGET: tuple = (BotStepKeyword.TARGET, N_('📤Please send the target channel link to upload to'))
    UPLOAD_R_PATH: tuple = (BotStepKeyword.PATH, N_('📁Please send the local folder path to upload'))
    UPLOAD_R_TARGET: tuple = (BotStepKeyword.TARGET, N_('📁Please send the target channel link to upload to'))
    FORWARD_ORIGIN: tuple = (BotStepKeyword.ORIGIN, N_('↗️Please send the source channel link'))
    FORWARD_TARGET: tuple = (BotStepKeyword.TARGET, N_('↗️Please send the target channel link to forward to'))
    FORWARD_START_ID: tuple = (BotStepKeyword.START_ID, N_('↗️Please send the start message ID (number)'))
    FORWARD_END_ID: tuple = (BotStepKeyword.END_ID, N_('↗️Please send the end message ID (number)'))
    LISTEN_DOWNLOAD_ORIGIN: tuple = (BotStepKeyword.ORIGIN, N_('🕵️Please send the channel link to listen and download'))
    LISTEN_FORWARD_ORIGIN: tuple = (BotStepKeyword.ORIGIN, N_('📲Please send the channel link to listen'))
    LISTEN_FORWARD_TARGET: tuple = (BotStepKeyword.TARGET, N_('📲Please send the target channel link to forward to'))


class BotMessage:
    RIGHT: str = N_('✅The following links have created download tasks:\n')
    INVALID: str = N_('🚫The following links are invalid and have been removed:\n')
    TASK_ASSIGN: str = N_('🌟Task assigned.')
    TOO_MANY_MESSAGE: str = N_('⚠️Message too long, will not display each item this time.')
    TOO_MANY_INVALID_DOWNLOAD_MESSAGE: str = N_(
        '⚠️{count} messages were skipped for download because they are invalid; too many to list individually.')
    TOO_MANY_INVALID_FORWARD_MESSAGE: str = N_(
        '⚠️{count} messages were skipped for forwarding because they no longer exist; too many to list individually.')


class BotButton:
    GITHUB: str = '📦GitHub'
    SUBSCRIBE_CHANNEL: str = N_('📌Subscribe channel')
    VIDEO_TUTORIAL: str = N_('🎬Video tutorial')
    PROXY_SELLER: str = N_('🛒Buy proxy')
    PAY: str = N_('💰Support author')
    OPEN_NOTICE: str = N_('💬Startup notice|Disabled ❌')
    CLOSE_NOTICE: str = N_('💬Startup notice|Enabled ✅')
    LINK_TABLE: str = N_('🔗Link statistics')
    COUNT_TABLE: str = N_('➕Count statistics')
    UPLOAD_TABLE: str = N_('📤Upload statistics')
    HELP_PAGE: str = N_('🛎️Help page')
    CLICK_VIEW: str = N_('🖱Click to view')
    CLICK_DOWNLOAD: str = N_('🖱Click to download')
    DOWNLOAD: str = N_('⬇️Download')
    DOWNLOAD_UPLOAD: str = N_('↕️Download then upload')
    TASK_ASSIGN: str = N_('🌟Task assigned')
    RETRIEVE_MESSAGE: str = N_('🔎Retrieving messages')
    RETRIEVE_COMMENT: str = N_('🔎Retrieving comments')
    ASSIGNING_TASK: str = N_('🚛Assigning tasks')
    DOWNLOAD_TASK_DOING: str = N_('⬇️Download task in progress')
    DOWNLOAD_TASK_DONE: str = N_('✅Download task completed')
    TASK_CANCEL: str = N_('🗑️Task cancelled')
    EXECUTE_TASK: str = N_('▶️Execute task')
    CANCEL_TASK: str = N_('⏹️Cancel task')
    OK: str = N_('✅OK')
    CANCEL: str = N_('❌Cancel')
    DROP: str = N_('🗑️Remove')
    REMOVE_AUTH: str = N_('🗑️Remove authorization')
    IGNORE: str = N_('👁️‍🗨️Ignore')
    RETURN: str = N_('🔙Back')
    CONFIRM_AND_RETURN: str = N_('✅Confirm and back')
    CANCEL_AND_RETURN: str = N_('↩️Cancel and back')
    LOOKUP_LISTEN_INFO: str = N_('🔍View listening info')
    LOOKUP_AUTH_INFO: str = N_('🔍View authorized users')
    AUTH: str = N_('🔑Add/remove authorized users')
    VIEW_AUTH_LIST: str = N_('👥View authorization list')
    EXPORT_TABLE: str = N_('📊Export table')
    RESELECT: str = N_('🔄Reselect')
    SETTING: str = N_('⚙️Settings')
    MENU_DOWNLOAD: str = N_('📁Download')
    MENU_LISTEN: str = N_('🕵️Listen')
    MENU_UPLOAD: str = N_('📤Upload')
    DOWNLOAD_MENU_TITLE: str = N_('⬇️Create 「download」 task')
    LISTEN_MENU_TITLE: str = N_('🕵️Create 「listen」 task')
    UPLOAD_MENU_TITLE: str = N_('📤Create 「upload」 task')
    AUTH_MENU: str = N_('🔐Authorized users')
    LISTEN_DOWNLOAD_BTN: str = N_('🕵️Listen & download')
    LISTEN_FORWARD_BTN: str = N_('📲Listen & forward')
    OPEN_LINK_TABLE: str = N_('📊Export link table|Disabled ❌')
    CLOSE_LINK_TABLE: str = N_('📊Export link table|Enabled ✅')
    OPEN_COUNT_TABLE: str = N_('📊Export count table|Disabled ❌')
    CLOSE_COUNT_TABLE: str = N_('📊Export count table|Enabled ✅')
    OPEN_UPLOAD_TABLE: str = N_('📊Export upload table|Disabled ❌')
    CLOSE_UPLOAD_TABLE: str = N_('📊Export upload table|Enabled ✅')
    OPEN_EXIT_SHUTDOWN: str = N_('⏻Shut down on exit|Disabled ❌')
    CLOSE_EXIT_SHUTDOWN: str = N_('⏻Shut down on exit|Enabled ✅')
    ALREADY_REMOVE: str = N_('✅Removed')
    EXPORT_TABLE_SETTING: str = N_('📊Export table settings')
    FORWARD_SETTING: str = N_('↗️Forward type settings')
    DOWNLOAD_SETTING: str = N_('📥Download type settings')
    UPLOAD_SETTING: str = N_('📤Upload behavior settings')
    OPEN_UPLOAD_DOWNLOAD: str = N_('Upload after download|Disabled ❌')
    CLOSE_UPLOAD_DOWNLOAD: str = N_('Upload after download|Enabled ✅')
    OPEN_UPLOAD_DOWNLOAD_DELETE: str = N_('Current|Keep local files 📚')
    CLOSE_UPLOAD_DOWNLOAD_DELETE: str = N_('Current|Delete local files 🗑')
    VIDEO_ON: str = N_('🎬Video ✅')
    PHOTO_ON: str = N_('🖼️Photo ✅')
    AUDIO_ON: str = N_('🎵Audio ✅')
    VOICE_ON: str = N_('🎤Voice ✅')
    ANIMATION_ON: str = '🎨GIF ✅'
    DOCUMENT_ON: str = N_('📄Document ✅')
    TEXT_ON: str = N_('💬Text message ✅')
    VIDEO_NOTE_ON: str = N_('📹Video note ✅')
    LIVE_PHOTO_ON: str = N_('📸Live photo ✅')
    VIDEO_OFF: str = N_('🎬Video ❌')
    PHOTO_OFF: str = N_('🖼️Photo ❌')
    AUDIO_OFF: str = N_('🎵Audio ❌')
    VOICE_OFF: str = N_('🎤Voice ❌')
    ANIMATION_OFF: str = '🎨GIF ❌'
    DOCUMENT_OFF: str = N_('📄Document ❌')
    TEXT_OFF: str = N_('💬Text message ❌')
    VIDEO_NOTE_OFF: str = N_('📹Video note ❌')
    LIVE_PHOTO_OFF: str = N_('📸Live photo ❌')
    DATE_RANGE_SETTING: str = N_('📅Set date range')
    SELECT_START_DATE: str = N_('⏮️Select start date')
    SELECT_END_DATE: str = N_('⏭️Select end date')
    INPUT_KEYWORD: str = N_('⌨️Please send me a keyword')
    DOWNLOAD_DTYPE_SETTING: str = N_('📝Set download type')
    KEYWORD_FILTER_SETTING: str = N_('🔑Set matching keyword')
    TOPIC_SETTING: str = N_('🗂️Include topic')
    ENABLE_ALL: str = N_('✅Enable all')
    DISABLE_ALL: str = N_('❌Disable all')
    TOPIC_PREV_PAGE: str = N_('⬅️Previous page')
    TOPIC_NEXT_PAGE: str = N_('Next page➡️')
    TOPIC_PAGE_INFO: str = '📄{page}/{total}'
    TOPIC_BACK_TO_TOP: str = N_('🔝Back to top')
    CONFIRM_KEYWORD: str = N_('✅Confirm keyword')
    INCLUDE_COMMENT: str = N_('✅Include comments')
    EXCLUDE_COMMENT: str = N_('❌Include comments')
    MATCH_FILE_NAME: str = N_('Current|File name included in matching ✅')
    NOT_MATCH_FILE_NAME: str = N_('Current|File name not included in matching ❌')
    CASE_SENSITIVE: str = N_('Current|Case sensitive ✅')
    NOT_CASE_SENSITIVE: str = N_('Current|Case insensitive ❌')
    MATCH_CAPTION: str = N_('Current|Caption included in matching ✅')
    NOT_MATCH_CAPTION: str = N_('Current|Caption not included in matching ❌')
    CMD_DOWNLOAD: str = N_('⬇️Download')
    CMD_UPLOAD: str = N_('📤Upload')
    CMD_UPLOAD_R: str = N_('📁Upload recursively')
    CMD_DOWNLOAD_CHAT: str = N_('💬Download channel')
    CMD_FORWARD: str = N_('↗️Forward')
