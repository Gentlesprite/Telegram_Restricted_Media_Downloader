# coding=UTF-8
# Author:Gentlesprite
# Software:PyCharm
# File:update_text.py
from trmd.language import _
from trmd.utils import safe_message
from trmd.enums import BotMessage


class UpdateText:
    @staticmethod
    def update_text(
            right_link: set,
            invalid_link: set
    ) -> list:
        n = '\n'
        right_msg = f'{BotMessage.RIGHT}{n.join(sorted(right_link))}' if right_link else ''
        invalid_msg = _('{invalid}{links}{newline}(see the terminal for details)').format(
            invalid=BotMessage.INVALID,
            links=n.join(sorted(invalid_link)),
            newline=n
        ) if invalid_link else ''
        return safe_message(f'{right_msg}{n}{invalid_msg}')
