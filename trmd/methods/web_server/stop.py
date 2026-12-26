# coding=UTF-8
# Author:Gentlesprite
# Software:PyCharm
# File:stop.py
import threading

from trmd import log
from trmd.language import _


class Stop:
    def stop(self) -> None:
        """停止网页面板。"""
        if self.state is not None:
            self.close_login()
        srv = self.server
        if srv is None:
            return
        self.server = None
        # 在守护线程中关闭serve_forever:避免仍有长连接/在途请求时shutdown()的
        # __is_shut_down.wait()永久阻塞,导致键盘中断后程序假死、需多次Ctrl+C才退出。
        shutdown_thread = threading.Thread(target=srv.shutdown, daemon=True)
        shutdown_thread.start()
        shutdown_thread.join(timeout=3)
        try:
            srv.server_close()
        except Exception as e:  # noqa: BLE001.
            log.debug(_('Failed to close the web panel listening socket due to "{error}"').format(
                error=e
            ))
        log.info(_('Web panel stopped.'))
