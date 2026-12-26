# coding=UTF-8
# Author:Gentlesprite
# Software:PyCharm
# File:groups_lock.py
class GroupsLock:
    def _groups_lock(self):
        """返回注册handler用的锁。

        2.2.27起复用dispatcher自带的_groups_lock,与库内add/remove_handler共用
        同一把锁,避免并发写groups时互相覆盖;2.2.26及更早版本没有该属性,
        回退到类属性_fallback_groups_lock(放类属性是为了不破坏pickle/deepcopy)。
        锁内不调用库的add/remove_handler,否则2.2.27的不可重入threading.Lock
        会二次加锁导致死锁。
        """
        lock = getattr(self.bot.dispatcher, '_groups_lock', None)
        return lock if lock is not None else self._fallback_groups_lock
