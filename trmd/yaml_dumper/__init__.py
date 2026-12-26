# coding=UTF-8
# Author:Gentlesprite
# Software:PyCharm
# File:__init__.py
import yaml


class CustomDumper(yaml.Dumper):

    def represent_none(self, data):
        """自定义将yaml文件中None表示为~。"""
        return self.represent_scalar('tag:yaml.org,2002:null', '~')


CustomDumper.add_representer(type(None), CustomDumper.represent_none)  # noqa.
