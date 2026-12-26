# coding=UTF-8
# Author:Gentlesprite
# Software:PyCharm
# File:help.py
from trmd import console
from trmd.enums import (
    Banner,
    GradientColor
)


class Help:
    def print_help(self, file=None):
        console.print(
            GradientColor.gen_gradient_text(
                text=Banner.TRMD,
                gradient_color=GradientColor.generate_gradient(
                    start_color='#fa709a',
                    end_color='#fee140',
                    steps=10)),
            style='bold',
            highlight=False
        )
        super().print_help(file)
