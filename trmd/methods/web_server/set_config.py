# coding=UTF-8
# Author:Gentlesprite
# Software:PyCharm
# File:set_config.py
import copy

from trmd import log
from trmd.language import _


class SetConfig:
    def set_config(self, directory=None, max_tasks=None, max_retries=None, confirm_directory: bool = False) -> dict:
        """按网页面板的请求一次性修改多项配置。

        Args:
            directory: 新的保存目录;None表示本次不修改。
            max_tasks: 形如{'download': int, 'upload': int}的并发数;None表示本次不修改。
            max_retries: 形如{'download': int, 'upload': int}的重试次数;None表示本次不修改。
            confirm_directory: 目录不存在时是否已确认创建(False则先返回need_confirm由前端二次确认)。

        Returns:
            dict: status为是否成功,失败时e_code为失败原因(多项问题时以换行分隔);
                目录待确认时额外返回need_confirm为True。
        """
        if self.downloader is None:
            return {'status': False, 'e_code': _('Config not loaded, cannot modify.')}
        error_parts: list = []
        need_confirm: bool = False  # 目录不存在;待其它错误都排除后再请求前端二次确认。
        tasks = self._check_number_pair(
            max_tasks,
            1,
            10,
            _('Concurrency'),
            _('{name} must be an integer between 1 and 10.'),
            error_parts
        )
        retries = self._check_number_pair(
            max_retries,
            1,
            None,
            _('Retry times'),
            _('{name} must be greater than 0.'),
            error_parts
        )
        if directory is not None:
            checked: dict = self._check_save_directory(directory, allow_create=confirm_directory)
            if checked.get('need_confirm'):
                need_confirm = True  # 目录不存在不是错误,先不与其它错误一起返回。
            elif not checked.get('status'):
                error_parts.append(checked.get('e_code') or _('Save directory invalid.'))
        if error_parts:
            # 存在不合法的项:先让用户改正,此时不提示创建目录(有一项不合法就一项都不改)。
            return {'status': False, 'e_code': '\n'.join(error_parts)}
        if need_confirm:
            # 其它项均合法,仅目录不存在:此时不落盘、不创建,交回前端二次确认后再提交。
            return {'status': False, 'need_confirm': True,
                    'e_code': _('Directory "{directory}" does not exist. Create it?').format(
                        directory=directory
                    )}
        save_config: dict = copy.deepcopy(self.downloader.user_config.config)  # 先在副本上改动:落盘失败时原配置不受影响。
        if directory is not None:
            save_config['save_directory'] = directory
        if tasks is not None:
            save_config['max_tasks'] = tasks
        if retries is not None:
            save_config['max_retries'] = retries
        if not self.downloader.user_config.save_config(save_config):  # 多项改动合并后,整个请求只在这里写一次配置文件。
            return {'status': False, 'e_code': _('Config file save failed, please retry later.')}
        self.downloader.user_config.config = save_config
        if directory is not None:
            self.downloader.user_config.save_directory = directory
        if tasks is not None:
            self.downloader.user_config.max_download_task = tasks['download']
            self.downloader.user_config.max_upload_task = tasks['upload']
            self._adjust_client_semaphores(tasks['download'], tasks['upload'])
            self._wake_upload_waiters()  # 提高上传并发后,排队中的任务才会重新检查额度并开始上传。
        if retries is not None:
            self.downloader.user_config.max_download_retries = retries['download']
            self.downloader.user_config.max_upload_retries = retries['upload']
        log.info(
            _('Runtime config modified successfully, save directory: "{save_dir}", download concurrency: "{download_tasks}", upload concurrency: "{upload_tasks}", download retries: "{download_retries}", upload retries: "{upload_retries}".').format(
                save_dir=self.downloader.user_config.save_directory,
                download_tasks=self.downloader.user_config.max_download_task,
                upload_tasks=self.downloader.user_config.max_upload_task,
                download_retries=self.downloader.user_config.max_download_retries,
                upload_retries=self.downloader.user_config.max_upload_retries
            ))
        return {'status': True}
