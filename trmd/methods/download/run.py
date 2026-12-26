# coding=UTF-8
# Author:Gentlesprite
# Software:PyCharm
# File:run.py
import pyrogram
from pyrogram.errors import (
    BadMsgNotification,
    SessionRevoked,
    SessionExpired,
    Unauthorized,
    AuthKeyUnregistered
)
from sqlite3 import OperationalError

from trmd import (
    log,
    console,
    REQUIRE_KURIGRAM_VERSION
)
from trmd.language import _
from trmd.types import (
    DownloadTask,
    UploadTask
)
from trmd.stdio import (
    MetaData,
    ConnectionStatus
)
from trmd.utils import (
    ctrl_c,
    check_environment,
    get_executable_path,
    check_kurigram_version
)
from trmd.path_tool import safe_delete
from trmd.enums import Issues


class Run:
    def run(self) -> None:
        run_error: bool = False
        try:
            check_environment()
            MetaData.print_meta()
            self.statistical_table.print_env_table(self.user_config)
            self.statistical_table.print_config_table(self.user_config)
            self.loop.run_until_complete(self._download_media_from_links())
        except KeyError as e:
            run_error: bool = True
            if str(e) == '0':
                log.error(
                    _('「Network」 or 「proxy issue」: with a normal network connection, check:\nwhether 「VPN」 is available and whether the 「software proxy」 is configured correctly.'))
                console.print(Issues.PROXY_CONFIG_TIP)
                raise SystemExit(1)
            log.exception(_('Runtime error due to "{error}"').format(error=e))
        except BadMsgNotification as e:
            run_error: bool = True
            log.exception(_('Runtime error due to "{error}"').format(error=e))
        except (SessionRevoked, AuthKeyUnregistered, SessionExpired, Unauthorized) as e:
            log.error(_('Error while logging in due to "{error}"').format(error=e))
            res: bool = safe_delete(file_p_d=self.user_config.work_directory)
            run_error: bool = True
            if res:
                log.warning(_('Account invalid; old session file deleted. Restart the software.'))
            else:
                log.error(_(
                    'Account invalid; manually delete the session directory: "{session_directory}", '
                    'then restart the software.').format(
                    session_directory=self.user_config.work_directory))
        except (ConnectionError, TimeoutError) as e:
            run_error: bool = True
            if not self.user_config.enable_proxy:
                log.error(
                    _('Login timed out, please reopen the software to try logging in again due to "{error}"').format(
                        error=e
                    ))
                console.print(Issues.PROXY_CONFIG_TIP)
            else:
                log.error(
                    _('Network connection failed, please check whether VPN is available due to "{error}"').format(
                        error=e
                    ))
        except AttributeError as e:
            run_error: bool = True
            log.error(
                _('Login timed out, please reopen the software to try logging in again due to "{error}"').format(
                    error=e
                ))
            package_name = 'kurigram'
            require_version = '.'.join(map(str, REQUIRE_KURIGRAM_VERSION))
            None if check_kurigram_version(warning=False) else console.print(
                Issues.UPDATE_PACKAGE_TIP.format(
                    package_name=package_name,
                    current_version=pyrogram.__version__,
                    require_version=require_version,
                    command=f'{get_executable_path()} -m pip install {package_name}=={require_version}'
                )
            )
        except KeyboardInterrupt:
            console.log(_('⌨️ Keyboard interrupt by user.'))
        except OperationalError as e:
            run_error: bool = True
            log.error(
                _('Detected multiple instances using the same SESSION due to "{error}"').format(
                    error=e
                ))
            console.print(Issues.MULTI_SESSION_TIP.format(executable=get_executable_path()))
        except Exception as e:
            run_error: bool = True
            log.exception(msg=_('Runtime error due to "{error}"').format(error=e))
        finally:
            self.is_running = False
            if self.scheduler:
                self.scheduler.cancel()
                self.scheduler = None
            self.web.stop()
            ConnectionStatus.stop()
            self.pb.progress.stop()
            self.stop()
            if not run_error:
                self.statistical_table.print_link_table(
                    link_tasks=DownloadTask.TASKS,
                    export=self.gc.get_config('export_table').get('link')
                )
                self.statistical_table.print_count_table(
                    export=self.gc.get_config('export_table').get('count')
                )
                self.statistical_table.print_upload_table(
                    upload_tasks=UploadTask.TASKS,
                    export=self.gc.get_config('export_table').get('upload')
                )
                MetaData.pay()
                self.process_shutdown(60) if len(self.running_log) == 2 else None  # v1.2.8如果并未打开客户端执行任何下载,则不执行关机。
            ctrl_c()
