# coding=UTF-8
# Author:Gentlesprite
# Software:PyCharm
# File:callback_data.py
class CallbackData:
    MAX_ITEMS: int = 100  # 最多保留100条按钮消息的参数,超出后删除最早创建的,避免长时间运行后内存无限增长。

    def __init__(self):
        self.data: dict = {}

    def set(self, message_id: int, meta: dict) -> None:
        """按消息ID存参数,超出上限时删除最早创建的一条。"""
        # 消息ID仅在同一Chat内唯一,多用户私聊撞号会串数据;若需彻底隔离,改用(chat_id,message_id)作key。
        if len(self.data) >= self.MAX_ITEMS:
            first_key = next(iter(self.data))
            self.data.pop(first_key)
        self.data[message_id] = meta
