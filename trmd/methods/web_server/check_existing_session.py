# coding=UTF-8
# Author:Gentlesprite
# Software:PyCharm
# File:check_existing_session.py
import asyncio

import pyrogram
from pyrogram.errors import Unauthorized
from sqlite3 import OperationalError

from trmd import log
from trmd.language import _
from trmd.enums import WebLoginPhase


class CheckExistingSession:
    async def _check_existing_session(self) -> bool:
        """连接并用本地session校验登录态;返回True表示已恢复登录或遇致命错误,drive应结束。"""
        state = self.state
        try:
            await asyncio.wait_for(self.connect(), timeout=self.LOGIN_START_TIMEOUT)
            me = await asyncio.wait_for(self.client.get_me(), timeout=self.LOGIN_START_TIMEOUT)
        except Unauthorized:
            state.phase = WebLoginPhase.REQUIRED
            state.error = None
            await self.terminate()
            return False
        except OperationalError as e:
            state.fatal = e  # 多开共用SESSION等数据库锁异常,交由wait_ready向外抛给主流程。
            state.done.set()
            return True
        except Exception as e:  # noqa: BLE001.
            state.phase = WebLoginPhase.UNAVAILABLE
            state.error = self.error_code(e)
            await self.terminate()
            log.warning(_('Telegram connection check failed due to "{error}"').format(error=self.error_code(e)))
            return False
        if isinstance(me, pyrogram.types.User):
            await self.finish(me)
            return True
        await self.terminate()
        state.phase = WebLoginPhase.SETUP
        return True
