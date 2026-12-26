# coding=UTF-8
# Author:Gentlesprite
# Software:PyCharm
# File:logout.py
from trmd.utils import reset_web_session


class Logout:
    def logout(self) -> None:
        """退出登录:重新生成令牌并持久化,使所有已下发的Cookie失效。"""
        self.token = reset_web_session()
        if self.state is not None:
            self.state.granted = False  # 防止退出后轮询登录状态又自动下发新Cookie。
