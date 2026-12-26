# coding=UTF-8
# Author:Gentlesprite
# Software:PyCharm
# File:remove_handler.py
from trmd import log
from trmd.language import _


class RemoveHandler:
    def remove_handler(self, handler, group: int = 0):
        """从指定的group中移除handler。group或handler不存在时静默跳过(与旧实现一致)。

        同样在_groups_lock保护的临界区内以copy-on-write整体替换groups。
        """
        dispatcher = self.bot.dispatcher
        with self._groups_lock():
            groups = {g: list(handlers) for g, handlers in dispatcher.groups.items()}
            if handler not in groups.get(group, []):
                return
            groups[group].remove(handler)
            dispatcher.groups = groups
        log.info(_('Removed handler from group={group}, remaining handler count: {count}').format(
            group=group,
            count=len(groups[group])
        ))
