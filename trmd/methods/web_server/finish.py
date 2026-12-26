# coding=UTF-8
# Author:Gentlesprite
# Software:PyCharm
# File:finish.py
import pyrogram

from trmd import log
from trmd.language import _
from trmd.enums import WebLoginPhase


class Finish:
    async def finish(self, user: pyrogram.types.User) -> None:
        """保存会话并放行主启动流程,初始化交由Client.start()统一完成。"""
        state = self.state
        await self.terminate()
        state.user = user
        state.account = {
            'id': str(user.id),
            'name': user.full_name or str(user.id)
        }
        state.phase = WebLoginPhase.CONNECTED
        state.error = None
        state.attempt = ''
        state.qr_svg = ''
        state.token = ''
        state.granted = True
        state.authorized = True
        state.done.set()
        log.info(_('Telegram login succeeded as "{name}".').format(name=state.account['name']))
