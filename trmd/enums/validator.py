# coding=UTF-8
# Author:Gentlesprite
# Software:PyCharm
# File:validator.py
import os
import ipaddress

from typing import Union

from trmd import log
from trmd.language import _
from trmd.enums.download import DownloadType, SaveDirectoryPrefix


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
                    log.warning(_('Unexpected parameter "{api_id}", not 「a pure number」, please re-enter!').format(
                        api_id=api_id
                    ))
                    return False
            else:
                log.warning(
                    _('Unexpected parameter "{api_id}" may be 「api_hash」, please enter the correct 「api_id」!').format(
                        api_id=api_id
                    ))
                return False
        except (AttributeError, TypeError):
            log.error(_('When manually editing config.yaml, api_id must be quoted!'))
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
