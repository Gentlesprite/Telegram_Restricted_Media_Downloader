# coding=UTF-8
# Author:Gentlesprite
# Software:PyCharm
# Time:2025-2-25 01:32:00
# File:config.py
import os
import logging
import datetime
import platform
import threading

from typing import Union

from trmd import (
    log,
    yaml,
    console,
    PLATFORM,
    CustomDumper,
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
from trmd.stdio import MetaData
from trmd.path_tool import (
    gen_backup_config,
    safe_scan_directory_file
)
from trmd.utils import get_work_directory
from trmd.web import Web
from trmd.enums import (
    Validator,
    DownloadType,
    ProcessConfig
)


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
                console.log(_('Config file not found, a new template has been generated.'))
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
                console.print(_('「Note」Link paths and save_directory cannot contain quotes.'), style='#B1DB74')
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
        """读取系统代理设置,返回遵循config.yaml proxy字段结构的字典或None。"""
        getter = ProcessConfig.get_windows_proxy if platform.system() == 'Windows' else ProcessConfig.get_unix_proxy
        proxy = getter()
        if proxy is None:
            return None
        return {
            'enable_proxy': True,
            'scheme': proxy.get('scheme'),
            'hostname': proxy.get('hostname'),
            'port': proxy.get('port'),
            'username': proxy.get('username'),
            'password': proxy.get('password')
        }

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
