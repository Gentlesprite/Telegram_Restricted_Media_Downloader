# coding=UTF-8
# Author:Gentlesprite
# Software:PyCharm
# File:network.py
import os
import socket
import string
import random
import sqlite3

import pyrogram

from trmd import (
    log,
    TRMD_WEB_SESSION
)
from trmd.language import _
from trmd.path_tool import safe_delete


def get_local_ip() -> str:
    # 优先UDP探测(Windows/普通Linux有效)。
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sock:
        try:
            sock.connect(('10.255.255.255', 1))  # 不发送数据，仅让内核选择出口网卡。
            return sock.getsockname()[0]
        except OSError:
            pass
        except Exception:  # noqa.
            pass

    # 回退:ioctl枚举默认路由网卡(群晖DSM拒绝连广播地址,需要这条)。
    # 纯标准库,Windows上fcntl导入失败会落到最后的 127.0.0.1,
    # 而 Windows的UDP探测本就会成功,不会走到这里。
    try:
        import fcntl
        import struct

        iface: str = ''
        with open('/proc/net/route', 'r', encoding='UTF-8') as f:
            for line in f.readlines()[1:]:
                parts = line.strip().split()
                # 目标为00000000即默认路由,取它的出口网卡名。
                if len(parts) >= 2 and parts[1] == '00000000':
                    iface = parts[0]
                    break
        if iface:
            with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
                # SIOCGIFADDR = 0x8915,返回结构的20:24位是IPv4地址。
                res = fcntl.ioctl(s.fileno(), 0x8915, struct.pack('256s', iface[:15].encode()))
                return socket.inet_ntoa(res[20:24])
    except (OSError, ImportError, ValueError):
        pass
    except Exception:  # noqa.
        pass

    return '127.0.0.1'


def check_bot_session(bot_client: pyrogram.Client, with_delete: bool = False) -> bool:
    """比对bot会话绑定的账号与当前token是否一致,一致返回True。

    token形如123456:ABC,冒号前即bot的用户ID。session为SQLite文件,sessions表的
    user_id列保存授权账号。换bot后两者不一致时返回False,with_delete为真则删除会话。

    Args:
        bot_client: 待检查的机器人客户端。
        with_delete: 不一致并且会话存在,是否删除会话,默认False。

    Returns:
        bool: 会话与token一致返回True,否则返回False。
    """
    connection = None
    try:
        if not bot_client.bot_token or ':' not in bot_client.bot_token:
            return False
        expected_id = bot_client.bot_token.split(':', 1)[0]
        if not expected_id.isdigit():
            return False
        if bot_client.storage.in_memory:
            return False
        database = str(bot_client.storage.database)
        if not os.path.isfile(database):
            return False
        connection = sqlite3.connect(f'file:{database}?mode=ro&immutable=1', uri=True)
        row = connection.execute('SELECT user_id FROM sessions').fetchone()
        stored_id = str(row[0]) if row and row[0] is not None else None
        connection.close()  # 删除前先关闭连接,否则Windows上文件被占用无法删除。
        connection = None
        if stored_id == expected_id:
            return True
        if with_delete:
            database_deleted = safe_delete(database)
            journal = f'{database}-journal'
            if os.path.isfile(journal):
                safe_delete(journal)
            if database_deleted:
                log.info(
                    _('The bot session does not match the current token, the old session has been deleted and will be reauthorized on startup.'))
            else:
                log.warning(
                    _('The bot session does not match the current token, but failed to delete the old session file "{paths}", please try to delete it manually and restart the software, the new bot_token will not take effect until it is completely deleted.').format(
                        paths=database
                    )
                )
        return False
    except sqlite3.Error:
        return False
    except Exception as e:
        log.warning(_('Failed to check the bot session due to "{error}"').format(error=e))
        return False
    finally:
        if isinstance(connection, sqlite3.Connection):
            connection.close()


async def get_my_id(client: pyrogram.Client) -> int:
    me = await client.get_me()
    return me.id


def gen_random_credential() -> dict:
    chars = string.ascii_letters + string.digits
    username = ''.join(random.choices(chars, k=8))
    password = ''.join(random.choices(chars, k=12))
    return {
        'username': username,
        'password': password
    }


def gen_random_token(length: int = 32) -> str:
    """生成指定长度的随机令牌。"""
    chars: str = string.ascii_letters + string.digits
    return ''.join(random.choices(chars, k=length))


def reset_web_session() -> str:
    """重新生成并持久化网页面板的令牌,使此前下发的Cookie全部失效。"""
    token: str = gen_random_token()
    try:
        with open(file=TRMD_WEB_SESSION, mode='w', encoding='UTF-8') as f:
            f.write(token)
    except OSError as e:
        log.warning(_('Failed to reset the web panel token due to "{error}"').format(error=e))
    return token


def get_web_session() -> str:
    """读取网页面板令牌,不存在时生成并持久化,以便浏览器在软件重启后依然免密。"""
    try:
        with open(file=TRMD_WEB_SESSION, mode='r', encoding='UTF-8') as f:
            token: str = f.read().strip()
        if token:
            return token
    except OSError:
        pass
    token: str = gen_random_token()
    try:
        with open(file=TRMD_WEB_SESSION, mode='w', encoding='UTF-8') as f:
            f.write(token)
        log.info(_('Web panel token generated: "{token}".').format(token=TRMD_WEB_SESSION))
    except OSError as e:
        log.warning(_('Failed to save the web panel token due to "{error}"').format(error=e))
    return token
