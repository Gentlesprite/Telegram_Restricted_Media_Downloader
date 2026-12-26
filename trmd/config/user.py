# coding=UTF-8
# Author:Gentlesprite
# Software:PyCharm
# File:user.py
import os
import datetime
import threading

from typing import Union

from trmd import (
    log,
    yaml,
    console,
    PLATFORM
)
from trmd.yaml_dumper import CustomDumper
from trmd.language import _
from trmd.parser import PARSE_ARGS
from trmd.path_tool import (
    gen_backup_config,
    safe_scan_directory_file
)
from trmd.utils import get_work_directory
from trmd.config.base import BaseConfig
from trmd.config.web import WebConfig


class UserConfig(BaseConfig):
    CONFIG_LOCK: threading.Lock = threading.Lock()  # 串行化多线程与异步回调对同一份配置文件的写入。
    DIRECTORY_NAME: str = get_work_directory()  # 获取软件工作绝对目录。
    FILE_NAME: str = 'config.yaml'  # 配置文件名。
    PATH: str = os.path.join(DIRECTORY_NAME, FILE_NAME)
    TEMPLATE: dict = {
        'api_id': None,
        'api_hash': None,
        'bot_token': None,
        'session_directory': None,
        'proxy': {
            'enable_proxy': None,
            'scheme': None,
            'hostname': None,
            'port': None,
            'username': None,
            'password': None
        },
        'links': None,
        'save_directory': None,  # v1.3.0 将配置文件中save_path的参数名修改为save_directory。
        'temp_directory': None,
        'max_tasks': {
            'download': None,
            'upload': None
        },
        'is_shutdown': None,
        'download_type': None,
        'max_retries': {
            'download': None,
            'upload': None
        }
    }
    TEMP_DIRECTORY: str = os.path.join(os.getcwd(), 'temp')
    BACKUP_DIRECTORY: str = 'ConfigBackup'
    ABSOLUTE_BACKUP_DIRECTORY: str = os.path.join(DIRECTORY_NAME, BACKUP_DIRECTORY)
    WORK_DIRECTORY: str = os.path.join(os.getcwd(), 'sessions')

    def __init__(self):
        super().__init__()
        self.config_path: str = PARSE_ARGS.config if PARSE_ARGS.config.endswith('.yaml') else UserConfig.PATH
        self.platform: str = PLATFORM
        self.history_timestamp: dict = {}
        self.input_link: list = []
        self.last_record: dict = {}
        self.difference_timestamp: dict = {}
        self.download_type: list = []
        self.record_dtype: set = set()
        self.record_flag: bool = False
        self.modified: bool = False
        self.get_last_history_record()
        self.is_change_account: bool = True
        self.re_config: bool = False
        self.config_guide()
        self.config: dict = self.load_config()  # v1.3.0 修复重复询问重新配置文件。
        self.api_hash = self.config.get('api_hash')
        self.api_id = self.config.get('api_id')
        self.bot_token = self.config.get('bot_token')
        self.download_type: list = self.config.get('download_type')
        self.is_shutdown: bool = self.config.get('is_shutdown')
        self.links: str = self.config.get('links')
        self.max_download_task: int = self.config.get('max_tasks', {'download': 3}).get('download')
        self.max_download_retries: int = self.config.get('max_retries', {'download': 5}).get('download')
        self.max_upload_task: int = (self.config.get('max_tasks') or {}).get('upload', 3) or 3
        self.max_upload_retries: int = (self.config.get('max_retries') or {}).get('upload', 3) or 3
        self.proxy: dict = self.config.get('proxy', {})
        self.enable_proxy: bool = self.proxy.get('enable_proxy', False)
        self.save_directory: str = self.config.get('save_directory')
        self.work_directory: str = PARSE_ARGS.session or (
                self.config.get('session_directory') or UserConfig.WORK_DIRECTORY)
        self.temp_directory: str = PARSE_ARGS.temp or (self.config.get('temp_directory') or UserConfig.TEMP_DIRECTORY)

    def get_last_history_record(self) -> None:
        """获取最近一次保存的历史配置文件。"""
        # 首先判断是否存在目录文件。
        try:
            res: list = safe_scan_directory_file(UserConfig.ABSOLUTE_BACKUP_DIRECTORY)
        except FileNotFoundError:
            return
        except Exception as e:
            log.error(_('Error reading the history file due to "{error}"').format(error=e))
            return
        file_start: str = 'history_'
        file_end: str = '_config.yaml'

        now_timestamp: float = datetime.datetime.now().timestamp()  # 获取当前的时间戳。
        if res:
            for i in res:  # 找出离当前时间最近的配置文件。
                try:
                    if i.startswith(file_start) and i.endswith(file_end):
                        format_date_str = i.replace(file_start, '').replace(file_end, '').replace('_', ' ')
                        to_datetime_obj = datetime.datetime.strptime(format_date_str, '%Y-%m-%d %H-%M-%S')
                        timestamp = to_datetime_obj.timestamp()
                        self.history_timestamp[timestamp] = i
                except ValueError:
                    pass
                except Exception:  # noqa.
                    pass
            for i in self.history_timestamp.keys():
                self.difference_timestamp[now_timestamp - i] = i
            if self.history_timestamp:  # 如果有符合条件的历史配置文件。
                self.last_record: dict = self.__find_history_config()

        else:
            return

    def __find_history_config(self) -> dict:
        """找到历史配置文件。"""
        if not self.history_timestamp:
            return {}
        if not self.difference_timestamp:
            return {}
        try:
            min_key: int = min(self.difference_timestamp.keys())
            min_diff_timestamp: str = self.difference_timestamp.get(min_key)
            min_config_file: str = self.history_timestamp.get(min_diff_timestamp)
            if not min_config_file:
                return {}
            last_config_file: str = os.path.join(UserConfig.ABSOLUTE_BACKUP_DIRECTORY, min_config_file)  # 拼接文件路径。
            with open(file=last_config_file, mode='r', encoding='UTF-8') as f:
                config: dict = yaml.safe_load(f)
            last_record: dict = self.__check_params(config, history=True)  # v1.1.6修复读取历史如果缺失字段使得flag置True。

            if last_record == UserConfig.TEMPLATE:
                # 从字典中删除当前文件。
                self.history_timestamp.pop(min_diff_timestamp, None)
                self.difference_timestamp.pop(min_key, None)
                # 递归调用。
                return self.__find_history_config()
            else:
                return last_record
        except Exception:  # noqa.
            return {}

    def add_missing_keys(self, target, template, log_message, history=False) -> None:
        """添加缺失的配置文件参数。"""
        for key, value in template.items():
            if key not in target:
                target[key] = value
                if not history:
                    console.log(log_message.format(key=key))
                    self.modified = True
                    self.record_flag = True

    def remove_extra_keys(self, target, template, log_message, history=False) -> None:
        """删除多余的配置文件参数。"""
        keys_to_remove: list = [key for key in target.keys() if key not in template]
        for key in keys_to_remove:
            target.pop(key)
            if not history:
                console.log(log_message.format(key=key))
                self.record_flag = True

    def __check_params(self, config: dict, history=False) -> dict:
        """检查配置文件的参数是否完整。"""
        # 如果 config 为 None，初始化为一个空字典。
        if config is None:
            config = {}

        # 处理父级参数。
        self.add_missing_keys(
            target=config,
            template=UserConfig.TEMPLATE,
            log_message=_('"{key}" not found in the config file, added.'),
            history=history
        )

        self.process_nesting(param_name='proxy', config=config)
        self.process_nesting(param_name='max_tasks', config=config)
        self.process_nesting(param_name='max_retries', config=config)

        # 删除父级模板中没有的字段。
        self.remove_extra_keys(
            target=config,
            template=UserConfig.TEMPLATE,
            log_message=_('"{key}" not in the template, removed.'),
            history=history
        )

        return config

    def load_config(self) -> dict:
        """加载一次当前的配置文件,并附带合法性验证、缺失参数的检测以及各种异常时的处理措施。"""
        config: dict = UserConfig.TEMPLATE.copy()
        try:
            if not os.path.exists(self.config_path):
                with open(file=self.config_path, mode='w', encoding='UTF-8') as f:
                    yaml.dump(UserConfig.TEMPLATE, f, Dumper=CustomDumper)
                console.log(_('Config file not found, a new template has been generated. . .'))
                self.re_config = True  # v1.3.4 修复配置文件不存在时,无法重新生成配置文件的问题。
            with open(self.config_path, 'r', encoding='UTF-8') as f:
                config: dict = yaml.safe_load(f)  # v1.1.4 加入对每个字段的完整性检测。
            compare_config: dict = config.copy() if config else {}
            config: dict = self.__check_params(config) if compare_config else None
            if config != compare_config or config == UserConfig.TEMPLATE:  # v1.3.4 修复配置文件所有参数都为空时报错问题。
                self.re_config = True
        except UnicodeDecodeError as e:  # v1.1.3 加入配置文件路径是中文或特殊字符时的错误提示,由于nuitka打包的性质决定,
            # 中文路径无法被打包好的二进制文件识别,故在配置文件时无论是链接路径还是媒体保存路径都请使用英文命名。
            self.re_config = True
            log.error(
                _('Encoding error reading the config file due to "{error}" (possibly Chinese or special characters in the save_directory). A new template has been generated.').format(
                    error=e
                ))
            self.backup_config(config, error_config=self.re_config)
        except Exception as e:
            self.re_config = True
            if os.path.isdir(self.config_path):
                log.error(
                    _('The configuration file path "{config_path}" is a directory, but a file was expected. Remove the directory or specify another file path with -c/--config, then restart the application.').format(
                        config_path=self.config_path
                    ))
                raise SystemExit(1)
            else:
                console.print(_('「Note」Link paths and save_directory cannot contain quotes!'), style='#B1DB74')
                log.error(
                    _('Invalid or corrupted config file detected. A new template has been generated due to "{error}"').format(
                        error=e
                    ))
            self.backup_config(config, error_config=self.re_config)
        finally:
            if config is None:
                self.re_config = True
                log.warning(_('Empty config file detected. A new template has been generated.'))
                config: dict = UserConfig.TEMPLATE.copy()
        return config

    def backup_config(
            self,
            backup_config: dict,
            error_config: bool = False,
            force: bool = False
    ) -> None:  # v1.2.9 更正backup_config参数类型。
        """备份当前的配置文件。"""
        if backup_config != UserConfig.TEMPLATE or force:  # v1.2.9 修复比较变量错误的问题。
            backup_path: str = gen_backup_config(
                old_path=self.config_path,
                absolute_backup_dir=UserConfig.ABSOLUTE_BACKUP_DIRECTORY,
                error_config=error_config
            )
            console.log(_('Original config file backed up to "{backup_path}"').format(
                backup_path=backup_path
            ), style='#B1DB74')
        else:
            console.log(_('The config is identical to the template, no backup needed.'))

    def config_guide(self) -> None:
        """默认以网页方式引导用户配置并保存配置文件。"""
        pre_load_config: dict = self.load_config()
        if self.re_config:
            web_config = WebConfig(user_config=self, initial=pre_load_config, last_record=self.last_record)
            submitted: Union[dict, None] = web_config.run()
            if submitted is None:
                raise SystemExit(0)
            pre_load_config = submitted
        pre_load_config.get(
            'max_tasks',
            {
                'download': pre_load_config.get('max_tasks', {}).get('download', 3),
                'upload': 3
            }
        )['upload'] = (pre_load_config.get('max_tasks') or {}).get('upload', 3) or 3
        pre_load_config.get(
            'max_retries',
            {
                'download': pre_load_config.get('max_retries', {}).get('download', 5),
                'upload': 3
            }
        )['upload'] = (pre_load_config.get('max_retries') or {}).get('upload', 3) or 3
        if not PARSE_ARGS.session:
            _session_directory = pre_load_config.get(
                'session_directory',
                UserConfig.WORK_DIRECTORY) or UserConfig.WORK_DIRECTORY
            pre_load_config['session_directory'] = _session_directory
        else:
            pre_load_config['session_directory'] = PARSE_ARGS.session
        if not PARSE_ARGS.temp:
            _temp_directory = pre_load_config.get(
                'temp_directory',
                UserConfig.TEMP_DIRECTORY) or UserConfig.TEMP_DIRECTORY
            pre_load_config['temp_directory'] = _temp_directory
        else:
            pre_load_config['temp_directory'] = PARSE_ARGS.temp
        self.save_config(pre_load_config)

    def save_config(self, config: dict) -> bool:
        temp_path: str = f'{self.config_path}.temp'
        with UserConfig.CONFIG_LOCK:  # 锁内只有同步文件IO(不含await、不调用其它加锁方法),不会死锁。
            try:
                with open(file=temp_path, mode='w', encoding='UTF-8') as f:
                    yaml.dump(config, f)
                os.replace(temp_path, self.config_path)  # 同一目录内的替换是原子操作。
            except Exception as e:
                log.error(_('Failed to save the config file due to "{error}"').format(error=e))
                return False
            finally:
                try:
                    if os.path.exists(temp_path):
                        os.remove(temp_path)
                except Exception:  # noqa.
                    pass
        log.info(_('Config file saved.'))
        return True
