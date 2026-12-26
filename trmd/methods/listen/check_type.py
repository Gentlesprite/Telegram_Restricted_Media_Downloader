# coding=UTF-8
# Author:Gentlesprite
# Software:PyCharm
# File:check_type.py
import pyrogram


class CheckType:
    def check_type(self, message: pyrogram.types.Message):
        for dtype, is_forward in self.gc.forward_type.items():
            if is_forward:
                result = getattr(message, dtype)
                if result:
                    return True
        return False
