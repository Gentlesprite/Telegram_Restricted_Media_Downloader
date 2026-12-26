# coding=UTF-8
# Author:Gentlesprite
# Software:PyCharm
# File:web.py
import threading
import platform

from typing import Union

from trmd import log
from trmd.language import _
from trmd.parser import PARSE_ARGS
from trmd.stdio import MetaData
from trmd.enums import (
    Validator,
    DownloadType,
    ProcessConfig
)


class WebConfig:
    """承载网页配置向导的表单校验,HTTP服务复用Web。"""

    def __init__(self, user_config, initial: dict, last_record: dict):
        self.user_config = user_config
        self.initial: dict = initial
        self.last_record: dict = last_record
        self.done: threading.Event = threading.Event()
        self.result: Union[dict, None] = None

    def run(self) -> Union[dict, None]:
        """以配置向导模式启动Web并阻塞等待用户提交,提交后保留同一实例供主面板复用。"""
        from trmd.web import Web
        web = Web(None, config_guide=self)
        MetaData.print_meta()
        if not web.start():
            return None
        try:
            self.done.wait()
        except KeyboardInterrupt:
            self.result = None
        finally:
            web.config_guide = None  # 退出向导模式,同一服务与端口继续承载主面板。
            self.user_config.config_web = web
        return self.result

    def finish(self, config: Union[dict, None]) -> None:
        """记录最终结果并唤醒主流程。"""
        self.result = config
        self.done.set()

    def save(self, config: dict) -> None:
        """保存配置并放行主流程。"""
        self.user_config.save_config(config)
        log.info(_('Config file saved.'))
        self.finish(config)

    @staticmethod
    def get_system_proxy() -> Union[dict, None]:
        """读取系统代理设置,返回包含scheme/hostname/port的字典或None。"""
        getter = ProcessConfig.get_windows_proxy if platform.system() == 'Windows' else ProcessConfig.get_unix_proxy
        return getter()

    def validate(self, payload: dict) -> tuple:
        """校验表单并组装完整配置字典,返回配置与字段级错误码。"""
        config: dict = self.user_config.TEMPLATE.copy()
        errors: dict = {}
        api_id: str = str(payload.get('api_id') or '').strip()
        api_hash: str = str(payload.get('api_hash') or '').strip().lower()
        if not Validator.is_valid_api_id(api_id):
            errors['api_id'] = 'invalid_api_id'
        else:
            config['api_id'] = api_id
        if not Validator.is_valid_api_hash(api_hash):
            errors['api_hash'] = 'invalid_api_hash'
        else:
            config['api_hash'] = api_hash

        bot_token: str = str(payload.get('bot_token') or '').strip()
        if bot_token and not Validator.is_valid_bot_token(bot_token):
            errors['bot_token'] = 'invalid_bot_token'
        else:
            config['bot_token'] = bot_token or None

        links: str = str(payload.get('links') or '').strip().strip('"')
        if not links and not bot_token:
            errors['links'] = 'invalid_links'
        elif links and not Validator.is_valid_links_file(links, create=True):
            errors['links'] = 'invalid_links'
        else:
            config['links'] = links or None

        save_directory: str = str(payload.get('save_directory') or '').strip().strip('"')
        if not Validator.is_valid_save_directory(save_directory):
            errors['save_directory'] = 'invalid_save_directory'
        else:
            config['save_directory'] = save_directory

        task_data: dict = payload.get('max_tasks', {}) if isinstance(payload.get('max_tasks'), dict) else {}
        retry_data: dict = payload.get('max_retries', {}) if isinstance(payload.get('max_retries'), dict) else {}
        defaults: dict = {
            'max_tasks': {'download': 3, 'upload': 3},
            'max_retries': {'download': 5, 'upload': 3}
        }
        for section, source in (('max_tasks', task_data), ('max_retries', retry_data)):
            config[section] = {}
            for field, default in defaults[section].items():
                value = source.get(field)
                if value in (None, ''):
                    config[section][field] = default
                elif Validator.is_valid_number(value) and (section != 'max_tasks' or int(value) <= 10):
                    config[section][field] = int(value)
                else:
                    errors[f'{section}.{field}'] = 'invalid_positive'
                    config[section][field] = default

        raw_types = payload.get('download_type')
        if not isinstance(raw_types, list) or not Validator.is_valid_download_type(raw_types):
            errors['download_type'] = 'invalid_download_type'
            config['download_type'] = list(DownloadType())
        else:
            config['download_type'] = ProcessConfig.set_dtype(raw_types)

        config['is_shutdown'] = bool(payload.get('is_shutdown'))
        config['session_directory'] = str(payload.get('session_directory') or '').strip().strip('"') or (
                PARSE_ARGS.session or self.user_config.WORK_DIRECTORY
        )
        config['temp_directory'] = str(payload.get('temp_directory') or '').strip().strip('"') or (
                PARSE_ARGS.temp or self.user_config.TEMP_DIRECTORY
        )

        proxy: dict = payload.get('proxy', {}) if isinstance(payload.get('proxy'), dict) else {}
        enable_proxy: bool = bool(proxy.get('enable_proxy'))
        config['proxy'] = {
            'enable_proxy': enable_proxy,
            'scheme': None,
            'hostname': None,
            'port': None,
            'username': None,
            'password': None
        }
        if enable_proxy:
            scheme: str = str(proxy.get('scheme') or '').strip().lower()
            hostname: str = str(proxy.get('hostname') or '').strip()
            raw_port = proxy.get('port')
            port = int(raw_port) if raw_port not in (None, '') and Validator.is_valid_number(raw_port) else None
            if not Validator.is_valid_scheme(scheme, ['http', 'socks4', 'socks5']):
                errors['proxy.scheme'] = 'invalid_proxy_scheme'
            else:
                config['proxy']['scheme'] = scheme
            try:
                if not Validator.is_valid_hostname(hostname):
                    raise ValueError('invalid hostname')
                config['proxy']['hostname'] = hostname
            except ValueError:
                errors['proxy.hostname'] = 'invalid_proxy_hostname'
            if port is None or not Validator.is_valid_port(port):
                errors['proxy.port'] = 'invalid_proxy_port'
            else:
                config['proxy']['port'] = port
            if proxy.get('username'):
                config['proxy']['username'] = str(proxy.get('username')).strip()
                config['proxy']['password'] = str(proxy.get('password') or '')
        return config, errors
