# coding=UTF-8
# Author:Gentlesprite
# Software:PyCharm
# File:retry_call.py
from trmd import console


class RetryCall:

    def _retry_call(self, notice, _future):
        self.pending_retry_tasks.discard(_future)  # 重试任务已结束,从待执行集合中移除。
        self.queue.task_done()
        console.log(notice, style='#FF4689')
