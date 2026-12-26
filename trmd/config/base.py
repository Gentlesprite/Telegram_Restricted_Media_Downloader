# coding=UTF-8
# Author:Gentlesprite
# Software:PyCharm
# File:base.py
import os

from typing import Union

from trmd import (
    log,
    yaml,
    console
)
from trmd.yaml_dumper import CustomDumper
from trmd.language import _
from trmd.utils import get_work_directory


class BaseConfig:
    FILE_NAME: str = 'base_config.yaml'
    PATH: str = os.path.join(get_work_directory(), FILE_NAME)
    TEMPLATE: dict = {}

    def __init__(self):
        self.config: dict = self.TEMPLATE.copy()
        self.config_path: str = self.PATH

    @staticmethod
    def add_missing_keys(target, template, log_message) -> None:
        """添加缺失的配置文件参数。"""
        for key, value in template.items():
            if key not in target:
                target[key] = value
                console.log(log_message.format(key=key))

    @staticmethod
    def remove_extra_keys(target, template, log_message) -> None:
        """删除多余的配置文件参数。"""
        keys_to_remove: list = [key for key in target.keys() if key not in template]
        for key in keys_to_remove:
            target.pop(key)
            console.log(log_message.format(key=key))

    def process_nesting(self, param_name: Union[str, dict], config):
        param_template = self.TEMPLATE.get(param_name)
        param_length = len(param_template)
        if param_name in config:
            param_template = self.TEMPLATE.get(param_name)
            param_config = config.get(param_name)
            if not isinstance(param_config, dict) or (
                    isinstance(param_config, dict) and len(param_config) != param_length):
                param_config: dict = {}
                config[param_name] = param_config
            self.add_missing_keys(
                target=param_config,
                template=param_template,
                log_message=_('"{key}" not found in the {section} config file, added.').format(
                    key='{key}',
                    section=param_name
                )
            )
            self.remove_extra_keys(
                target=param_config,
                template=param_template,
                log_message=_('"{key}" not in the {section} config file, removed.').format(
                    key='{key}',
                    section=param_name
                )
            )

    def __check_params(self, config: dict) -> None:
        """检查配置文件的参数是否完整。"""
        # 如果 config 为 None，初始化为一个空字典。
        if config is None:
            config = {}

        # 处理父级参数。
        self.add_missing_keys(
            target=config,
            template=self.TEMPLATE,
            log_message=_('"{key}" not found in the global config file, added.'))
        # 删除父级模板中没有的字段。
        self.remove_extra_keys(config, self.TEMPLATE, _('"{key}" not in the template, removed.'))

        if config != self.config:
            self.config = config
            self.save_config(self.config)

    def load_config(self) -> None:
        """加载全局配置文件。"""
        try:
            if not os.path.exists(self.PATH):
                with open(file=self.PATH, mode='w', encoding='UTF-8') as f:
                    yaml.dump(self.TEMPLATE, f, Dumper=CustomDumper)
                return
            with open(file=self.PATH, mode='r', encoding='UTF-8') as f:
                config = yaml.safe_load(f)
                if config:
                    self.config = config
                else:
                    raise ValueError(_('The file is empty or has invalid format'))
        except Exception as e:
            log.error(
                _('Invalid or corrupted global config file detected. A new template has been generated due to "{error}"').format(
                    error=e
                ))
            self.config: dict = self.TEMPLATE.copy()
            self.save_config(self.config)

    def save_config(self, config: dict) -> None:
        """保存配置文件。"""
        try:
            with open(file=self.config_path, mode='w', encoding='UTF-8') as f:
                yaml.dump(config, f)
            log.info(_('Global config file saved.'))
        except Exception as e:
            log.error(_('Failed to save the global config file due to "{error}"').format(
                error=e
            ))
        finally:
            self.config = config

    def get_config(self, param, error_param=None) -> Union[str, None]:
        """获取实时的配置文件。"""
        self.load_config()
        return self.config.get(param, error_param)
