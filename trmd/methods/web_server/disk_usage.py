# coding=UTF-8
# Author:Gentlesprite
# Software:PyCharm
# File:disk_usage.py
import os
import sys
import shutil

from trmd import log
from trmd.language import _
from trmd.stdio import MetaData


class DiskUsage:
    def disk_usage(self) -> dict:
        """返回保存目录所在磁盘的空间信息与缓存目录占用,供存储页展示。

        Windows按盘符根查询:盘符即文件系统边界,与路径中的通配符和中间层级无关。
        类UNIX只有一个根"/",而它可能跨多个挂载点(Docker的bind mount尤甚),
        故裁到保存目录最近的真实目录再查,才能命中真正的文件系统。
        Windows、Linux、macOS 统一由 shutil.disk_usage 读取(内部按平台调用
        GetDiskFreeSpaceEx 或 statvfs),因此读取本身无需按系统分支。

        Returns:
            dict: 磁盘的 directory、total、used、free、percent 及展示文本,
                  外加缓存目录的 cache_directory、cache_size、cache_text。
        """
        directory: str = self.downloader.user_config.save_directory if self.downloader else ''
        root: str = ''
        if directory:
            if sys.platform == 'win32':
                # Windows:盘符根即目标文件系统,无需解析%CHAT_NAME%等占位符。
                drive, __ = os.path.splitdrive(os.path.abspath(directory))
                root = drive + os.sep if drive else os.sep
            else:
                # 类UNIX:根目录可能跨挂载点,改裁到最近的真实目录再查。
                root = os.path.abspath(directory)
                drive, __ = os.path.splitdrive(root)
                volume: str = drive + os.sep if drive else os.sep
                while root and not os.path.isdir(root):
                    parent = os.path.dirname(root.rstrip(os.sep))
                    if not parent or parent == root:
                        root = ''
                        break
                    root = parent
                if root == volume:
                    root = ''  # 整条路径都不存在,不能拿根目录冒充。
        data: dict = {'directory': directory}
        try:
            usage = shutil.disk_usage(root or os.getcwd())
        except Exception as e:
            log.debug(_('Failed to read disk space due to "{error}"').format(error=e))
            data.update({'total': 0, 'used': 0, 'free': 0, 'percent': 0.0})
        else:
            total: int = int(usage.total)
            used: int = int(usage.used)
            free: int = int(usage.free)
            data.update({
                'total': total,
                'used': used,
                'free': free,
                'percent': round(used * 100 / total, 1) if total else 0.0,
                'used_text': _('Used {size}').format(size=MetaData.suitable_units_display(used)),
                'free_text': _('Free {size}').format(size=MetaData.suitable_units_display(free)),
                'total_text': _('Total {size}').format(size=MetaData.suitable_units_display(total))
            })
        data.update(self.cache_size())
        return data
