# coding=UTF-8
# Author:Gentlesprite
# Software:PyCharm
# File:get_listeners.py
from trmd import log
from trmd.language import _


class GetListeners:
    def get_listeners(self) -> dict:
        """获取已注册的监听下载与监听转发信息。

        Returns:
            dict: download为监听下载的频道链接;forward为监听转发的监听频道与转发频道。
        """
        result: dict = {'download': [], 'forward': []}
        if self.downloader is None:
            return result
        try:
            result['download'] = [str(link) for link in list(self.downloader.listen_download_chat)]
            for rule in list(self.downloader.listen_forward_chat):
                args: list = str(rule).split()
                if len(args) != 2:
                    continue  # 转发规则固定为"监听频道 转发频道"两段,异常规则直接跳过。
                result['forward'].append({'source': args[0], 'target': args[1]})
        except Exception as e:
            log.debug(_('Error getting listen info due to "{error}"').format(error=e))
        return result
