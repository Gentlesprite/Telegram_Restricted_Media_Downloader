# coding=UTF-8
# Author:Gentlesprite
# Software:PyCharm
# File:cache_size.py
import os
import time

from trmd.stdio import MetaData
from trmd.methods.web_server.base import WebBase


class CacheSize:
    def cache_size(self) -> dict:
        """统计缓存目录占用的磁盘空间,并按时间节流避免每次轮询都全盘遍历。

        缓存目录同样支持通配符,故逐级向上裁剪到最近的真实目录再遍历:
        占位符只是其下更深一层的子目录,同属一份缓存。

        Returns:
            dict: cache_directory、cache_size(字节)、cache_text(展示文本)。
        """
        directory: str = self.downloader.user_config.temp_directory if self.downloader else ''
        result: dict = {
            'cache_directory': directory,
            'cache_size': 0,
            'cache_text': '0.00B'
        }
        if not directory:
            return result
        now: float = time.monotonic()
        if now - self.cache_size_stamp >= WebBase.CACHE_SIZE_INTERVAL:
            # 先占位再遍历:遍历期间到来的请求直接复用上次结果,避免多线程叠加遍历同一目录。
            self.cache_size_stamp = now
            total: int = 0
            real: str = os.path.abspath(directory)
            drive, __ = os.path.splitdrive(real)
            volume: str = drive + os.sep if drive else os.sep
            while real and not os.path.isdir(real):
                parent: str = os.path.dirname(real.rstrip(os.sep))
                if not parent or parent == real:
                    real = ''
                    break
                real = parent
            if real == volume:
                # 缓存目录整条路径都不存在:不能把整个卷当成缓存统计,否则数字失去意义且遍历极慢。
                real = ''
            if real:
                for walk_root, __, files in os.walk(real):
                    for name in files:
                        try:
                            total += os.path.getsize(os.path.join(walk_root, name))
                        except OSError:
                            continue  # 文件正被下载占用或已删除,跳过即可。
            self.cache_size_value = total
        result['cache_size'] = self.cache_size_value
        result['cache_text'] = MetaData.suitable_units_display(self.cache_size_value)
        return result
