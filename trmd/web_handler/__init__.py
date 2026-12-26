# coding=UTF-8
# Author:Gentlesprite
# Software:PyCharm
# File:__init__.py
from http.server import BaseHTTPRequestHandler

from trmd.methods.web_handler import WebHandlerMethods


class WebHandler(WebHandlerMethods, BaseHTTPRequestHandler):
    pass
