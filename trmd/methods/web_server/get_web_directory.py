# coding=UTF-8
# Author:Gentlesprite
# Software:PyCharm
# File:get_web_directory.py
import os

from trmd import PACKAGE_DIRECTORY, log
from trmd.language import _
from trmd.methods.web_server.base import WebBase


class GetWebDirectory:
    @staticmethod
    def get_web_directory() -> tuple:
        """获取网页模板目录与静态资源目录,打包环境下资源与模块同级。"""
        package_directory: str = PACKAGE_DIRECTORY
        template_directory: str = os.path.join(package_directory, WebBase.TEMPLATE_DIRECTORY)
        static_directory: str = os.path.join(package_directory, WebBase.STATIC_DIRECTORY)
        log.info(_('Web template directory: "{template_dir}", static resource directory: "{static_dir}".').format(
            template_dir=template_directory,
            static_dir=static_directory
        ))
        return template_directory, static_directory
