# coding=UTF-8
# Author:Gentlesprite
# Software:PyCharm
# File:web_handler.py
from http.server import BaseHTTPRequestHandler

from trmd.methods.web_handler import WebHandlerMethods


class WebHandler(WebHandlerMethods, BaseHTTPRequestHandler):
    pass
