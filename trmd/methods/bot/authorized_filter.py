# coding=UTF-8
# Author:Gentlesprite
# Software:PyCharm
# File:authorized_filter.py
class AuthorizedFilter:
    @staticmethod
    async def authorized_filter(flt, _client, update) -> bool:
        """自定义授权过滤器,实时读取授权用户列表(flt.authorized_ids),支持热更新。"""
        user = getattr(update, 'from_user', None)
        uid = getattr(user, 'id', None)
        return uid is not None and uid in flt.authorized_ids
