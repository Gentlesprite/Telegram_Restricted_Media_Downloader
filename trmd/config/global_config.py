# coding=UTF-8
# Author:Gentlesprite
# Software:PyCharm
# File:global_config.py
import logging

from typing import Union

from trmd import (
    log,
    console,
    FILE_LOG_LEVEL,
    CONSOLE_LOG_LEVEL,
    GLOBAL_CONFIG_NAME,
    GLOBAL_CONFIG_PATH
)
from trmd.language import (
    _,
    lang
)
from trmd.parser import PARSE_ARGS
from trmd.config.base import BaseConfig


class GlobalConfig(BaseConfig):
    FILE_NAME: str = GLOBAL_CONFIG_NAME
    PATH: str = GLOBAL_CONFIG_PATH
    TEMPLATE: dict = {
        'notice': True,
        'file_log_level': logging.getLevelName(FILE_LOG_LEVEL),
        'console_log_level': logging.getLevelName(CONSOLE_LOG_LEVEL),
        'export_table': {
            'link': False,
            'count': False,
            'upload': False
        },
        'upload':
            {
                'download_upload': True,
                'delete': False
            },
        'forward_type':
            {
                'video': True,
                'photo': True,
                'audio': True,
                'document': True,
                'voice': True,
                'text': True,
                'animation': True,
                'video_note': True,
                'live_photo': True
            },
        'authorized_users': [],
        'language': ''
    }

    def __init__(self):
        super().__init__()
        self.default_upload_nesting = self.TEMPLATE.get('upload')
        self.default_forward_type_nesting = self.TEMPLATE.get('forward_type')
        self.load_config()
        self.__check_params(self.config.copy())
        self.resolve_language()
        self.download_upload: bool = self.get_nesting_config(
            default_nesting=self.default_upload_nesting,
            param='upload',
            nesting_param='download_upload'
        )
        self.upload_delete: bool = self.get_nesting_config(
            default_nesting=self.default_upload_nesting,
            param='upload',
            nesting_param='delete'
        )
        self.forward_type: dict = self.config.get('forward_type')
        self.authorized_users: list = self.config.get('authorized_users', [])
        self.language: str = self.config.get('language') or ''

    def resolve_language(self) -> None:
        """解析并持久化界面语言:命令行参数优先,配置为空时写入自动检测结果。"""
        cli_language: str = PARSE_ARGS.language if hasattr(PARSE_ARGS, 'language') else ''
        configured_language: str = str(self.config.get('language') or '')
        if cli_language and lang.is_supported(cli_language):
            language: str = lang.normalize(cli_language)
        elif configured_language and lang.is_supported(configured_language):
            language: str = lang.normalize(configured_language)
        else:
            language: str = lang.language
        self.config['language'] = language
        if configured_language != language:
            self.save_config(self.config)

    def get_nesting_config(self, default_nesting, param, nesting_param):
        return self.config.get(param, default_nesting).get(nesting_param)

    def save_config(self, config: dict) -> None:
        super().save_config(config)
        self.download_upload = self.get_nesting_config(
            default_nesting=self.default_upload_nesting,
            param='upload',
            nesting_param='download_upload'
        )
        self.upload_delete = self.get_nesting_config(
            default_nesting=self.default_upload_nesting,
            param='upload',
            nesting_param='delete'
        )
        self.forward_type: dict = self.config.get('forward_type')
        self.authorized_users: list = self.config.get('authorized_users', [])
        self.language: str = self.config.get('language') or ''
        p = _('Global config reloaded.')
        console.log(p, style='#FF4689')
        log.info(_('Global config reloaded: "{config}".').format(config=self.config))

    def __check_params(self, config: dict) -> None:
        if config is None:
            config = {}

        # 处理父级参数。
        self.add_missing_keys(
            target=config,
            template=self.TEMPLATE,
            log_message=_('"{key}" not found in the global config file, added.')
        )
        # 处理嵌套参数。
        self.process_nesting(param_name='export_table', config=config)
        self.process_nesting(param_name='upload', config=config)
        self.process_nesting(param_name='forward_type', config=config)
        # 校验授权用户列表,仅保留整数类型的用户ID。
        authorized_users: Union[list, object] = config.get('authorized_users')
        if not isinstance(authorized_users, list):
            config['authorized_users'] = []
        else:
            config['authorized_users'] = [
                uid for uid in authorized_users
                if isinstance(uid, int)
            ]
        # 删除父级模板中没有的字段。
        self.remove_extra_keys(
            target=config,
            template=self.TEMPLATE,
            log_message=_('"{key}" not in the template, removed.')
        )

        if config != self.config:
            self.config = config
            self.save_config(self.config)
