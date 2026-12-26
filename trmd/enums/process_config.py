# coding=UTF-8
# Author:Gentlesprite
# Software:PyCharm
# File:process_config.py
import os
import re

from typing import Optional

from trmd.enums.download import DownloadType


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
