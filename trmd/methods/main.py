# coding=UTF-8
# Author:Gentlesprite
# Software:PyCharm
# File:main.py
from .download import DownloadMethods
from .upload import UploadMethods
from .forward import ForwardMethods
from .listen import ListenMethods


class Methods(
    DownloadMethods,
    UploadMethods,
    ForwardMethods,
    ListenMethods,
):
    pass
