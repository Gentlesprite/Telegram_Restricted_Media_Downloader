# coding=UTF-8
# Author:Gentlesprite
# Software:PyCharm
# File:stop.py
import asyncio

from sqlite3 import ProgrammingError

from trmd import log
from trmd.language import _


class Stop:
    def stop(self) -> None:
        _prev_handler = self.loop.get_exception_handler()

        def _exception_handler(
                _loop,
                _context
        ):
            exc = _context.get('exception')
            if isinstance(exc, ProgrammingError):
                return
            if _prev_handler is not None:
                _prev_handler(_loop, _context)
            else:
                _loop.default_exception_handler(_context)

        self.loop.set_exception_handler(_exception_handler)
        for client in (self.client, self.bot):
            if client is None:
                continue
            try:
                if client.is_initialized:
                    client.stop()
                elif client.is_connected:
                    client.disconnect()
            except SystemExit:  # /exit的SystemExit从worker task重抛,此时terminate已执行到dispatcher.stop而中断,补完断开连接。
                client.is_initialized = False
                client.disconnect()
            except Exception as e:
                log.warning(_('Failed to stop the pyrogram client due to "{error}"').format(
                    error=e
                ))
        if self.storage_database is not None:
            try:
                # 先等待登记任务落库再关闭数据库,避免退出时丢失最后的记录。
                self.loop.run_until_complete(
                    asyncio.wait(self.pending_storage_tasks, timeout=5)
                ) if self.pending_storage_tasks else None
                self.loop.run_until_complete(self.storage_database.close())
            except Exception as e:
                log.warning(_('Failed to close the web storage database due to "{error}"').format(
                    error=e
                ))
