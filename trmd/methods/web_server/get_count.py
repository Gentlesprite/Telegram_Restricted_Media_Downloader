# coding=UTF-8
# Author:Gentlesprite
# Software:PyCharm
# File:get_count.py
from trmd.types import DownloadTask


class GetCount:
    def get_count(self) -> dict:
        """聚合下载任务的成功、失败、跳过与取消数量。"""
        count: dict = {'success': 0, 'failure': 0, 'skip': 0, 'cancelled': 0}
        if self.downloader is None:
            return count
        for name, value in list(vars(self.downloader.statistical_table).items()):
            if not isinstance(value, set):
                continue
            if name.startswith('success_'):
                count['success'] += len(value)
            elif name.startswith('failure_'):
                count['failure'] += len(value)
            elif name.startswith('skip_'):
                count['skip'] += len(value)
        # 链接级解析失败(如频道不存在)仅登记在 task.fail_id 的 -1 哨兵上,不写入 app 级 failure_* 集合。
        # 这里单独把这类失败计入失败总数,使网页"失败"卡片数字与实际可见的失败链接一致,且不污染 app 级统计。
        for _task in list(DownloadTask.TASKS.values()):
            if -1 in _task.fail_id:
                count['failure'] += 1
            count['cancelled'] += len(_task.cancel_id)
        return count
