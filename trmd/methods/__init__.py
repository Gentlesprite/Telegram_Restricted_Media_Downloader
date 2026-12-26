# coding=UTF-8
# Author:Gentlesprite
# Software:PyCharm
# File:__init__.py


def __getattr__(name):
    if name == 'Methods':
        from trmd.methods.main import Methods
        return Methods
    raise AttributeError(f'module {__name__!r} has no attribute {name!r}')
