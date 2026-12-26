# coding=UTF-8
# Author:Gentlesprite
# Software:PyCharm
# File:add_handler.py
from trmd import log
from trmd.language import _


class AddHandler:
    def add_handler(self, handler, group: int = 0):
        """添加handler到指定的group。

        自行维护groups,不走库的add_handler:2.2.26及更早版本的官方实现用
        create_task异步排队,调用返回时groups尚未变更,且remove不存在的group会抛ValueError。
        [#473](https://github.com/kurigram-org/kurigram/pull/473)在2.2.27
        改为同步+加锁+copy-on-write,但remove仍不静默。这里同步立即生效、不存在时
        静默跳过,也不依赖旧版官方实现所用的client.loop(2.2.27已删除该属性)。
        整体替换groups使handler_worker遍历中的旧字典不受影响,避免触发
        "dictionary changed size during iteration"。

        v1.9.0"设置关键词仅第一次生效"并非异步排队所致:8组对照实测中,add/remove
        用官方异步还是本实现都不影响结果;该问题的主修复是downloader.py在任务
        执行/取消时补的add_keyword_mode_handler(enable=False),用于关闭残留的
        输入模式handler。本写法不依赖库版本、无需运行时判断版本,
        add/remove结果与原自定义实现一致。

        写操作在_groups_lock保护的临界区内完成,防止多线程同时"读-拷贝-替换"
        丢handler。临界区只有字典拷贝与赋值,无await/IO,不会长时间阻塞事件循环。
        """
        dispatcher = self.bot.dispatcher
        with self._groups_lock():
            groups = {g: list(handlers) for g, handlers in dispatcher.groups.items()}
            groups.setdefault(group, []).append(handler)
            dispatcher.groups = groups
        log.info(_('Added handler to group={group}, current handler count: {count}').format(
            group=group,
            count=len(groups[group])
        ))
