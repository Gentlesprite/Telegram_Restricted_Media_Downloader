# coding=UTF-8
# Author:Gentlesprite
# Software:PyCharm
# File:start.py
import os
import threading

from http.server import ThreadingHTTPServer

from trmd import (
    log,
    console
)
from trmd.language import _
from trmd.enums import (
    Issues,
    WebMeta
)
from trmd.utils import is_docker


class Start:
    def start(self) -> bool:
        """在后台线程启动网页面板。"""
        from trmd.web_handler import WebHandler
        if self.server is not None:
            return True  # 已启动时保持幂等,避免重复创建服务与登录状态机。
        for directory in (self.template_directory, self.static_directory):
            if not os.path.isdir(directory):
                log.error(_('Web panel failed to start, web directory not found: "{directory}".').format(
                    directory=directory
                ))
                return False
        try:
            self.server = ThreadingHTTPServer((WebMeta.BIND_IP, self.port), WebHandler)  # type: ignore[arg-type]
        except OSError as e:
            log.error(_('Web panel failed to start due to "{error}"').format(error=e))
            return False
        self.server.web = self
        # 请求处理线程设为守护线程,退出时不会被网页面板的长连接/在途请求阻塞。
        self.server.daemon_threads = True
        self.thread = threading.Thread(target=self.server.serve_forever, name='TRMDWeb', daemon=True)
        self.thread.start()
        if self.state is not None:
            self.start_login()
        log.info(_('Web panel started, link: "{protocol}://{ip}:{port}".').format(
            protocol=WebMeta.PROTOCOL,
            ip=self.LOCAL_IP,
            port=self.port
        ))
        self.print_meta()
        console.log(Issues.DOCKER_HOST_IP_TIP, style='#5AC8FA') if is_docker() else None
        return True
