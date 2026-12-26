# coding=UTF-8
# Author:Gentlesprite
# Software:PyCharm
# File:cancel_listen_from_web.py
from trmd.language import _


class CancelListenFromWeb:
    async def cancel_listen_from_web(
            self,
            kind: str,
            link: str
    ) -> dict:
        """按网页面板的请求移除已注册的监听下载或监听转发。

        网页面板没有内联按钮可点,因此复用机器人命令:让用户端向机器人发送与注册监听
        完全一致的命令,机器人检测到监听已存在时直接移除,不再发送二次确认按钮。

        Args:
            kind: 监听类型,`download`为监听下载,`forward`为监听转发。
            link: 监听下载为频道链接;监听转发为"监听频道 转发频道"。

        Returns:
            dict: status为是否移除成功,失败时e_code为失败原因。
        """
        if not link:
            return {'status': False, 'e_code': _('Missing link to remove.')}
        if not self.is_bot_running or self.bot is None:
            return {'status': False, 'e_code': _('The bot is not running; cannot remove the listener.')}
        if kind == 'download':
            if link not in self.listen_download_chat:
                return {'status': False, 'e_code': _('This listen-and-download does not exist.')}
            text: str = f'/listen_download {link}'
        elif kind == 'forward':
            if link not in self.listen_forward_chat:
                return {'status': False, 'e_code': _('This listen-and-forward does not exist.')}
            text: str = f'/listen_forward {link}'
        else:
            return {'status': False, 'e_code': _('Unknown listen type.')}
        self.web_remove_listen.add(text)  # 先登记,确保机器人处理该命令时能识别为网页面板发起的移除。
        result = await self.send_message_to_bot(text=text)
        if isinstance(result, Exception) or result is None:
            self.web_remove_listen.discard(text)
            return {'status': False,
                    'e_code': _('Failed to send remove command due to "{result}"').format(result=result)}
        return {'status': True}
