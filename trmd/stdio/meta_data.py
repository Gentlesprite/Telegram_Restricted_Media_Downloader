# coding=UTF-8
# Author:Gentlesprite
# Software:PyCharm
# File:meta_data.py
from typing import (
    Union,
    Callable
)

import qrcode

from trmd import (
    console,
    __copyright__,
    __license__
)
from trmd.language import _
from trmd.enums import (
    Banner,
    GradientColor
)
from trmd.stdio.qrcode_render import QrcodeRender


class MetaData:
    USDT_TRC20 = 'TGVje1JfeCBqfnFLrzWs2Gd9sXBJep5bMt'
    AFDIAN_URL = 'https://afdian.com/a/Gentlesprite'
    WECHAT_PAY_URL = 'wxp://f2f0g8lKGhzEsr0rwtKWTTB2gQzs9Xg9g31aBvlpbILowMTa5SAMMEwn0JH1VEf2TGbS'

    @staticmethod
    def print_current_task_num(
            prompt: str,
            num: int
    ) -> None:
        console.log(f'{prompt}:{num}。', justify='right', style='#B1DB74')

    @staticmethod
    def check_run_env() -> bool:  # 检测是windows平台下控制台运行还是IDE运行。
        try:
            from ctypes import windll  # v1.2.9 避免非Windows平台运行时报错。
            return windll.kernel32.SetConsoleTextAttribute(windll.kernel32.GetStdHandle(-0xb), 0x7)  # noqa.
        except ImportError:  # v1.2.9 抛出错误代表非Windows平台。
            return True
        except Exception:  # noqa.
            return True

    @staticmethod
    def pay():
        if MetaData.check_run_env():  # 是终端才打印,生产环境会报错。
            try:
                console.print(
                    GradientColor.gen_gradient_text(
                        text=_('💰Support author'),
                        gradient_color=GradientColor.YELLOW2GREEN_10
                    ),
                    justify='center'
                )
                console.print(_('USDT TRC20:'), justify='center')
                console.print(MetaData.USDT_TRC20, justify='center')
                console.print(_('Alipay, WeChat:'), justify='center')
                console.print(
                    MetaData.qr_terminal_str(MetaData.WECHAT_PAY_URL),  # noqa.
                    justify='center'
                )
                console.print(_('Afdian:'), justify='center')
                console.print(MetaData.AFDIAN_URL, justify='center')
            except Exception:  # noqa.
                pass

    @staticmethod
    def print_meta():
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
        MetaData.print_about()
        MetaData.print_disclaimer()

    @staticmethod
    def print_about():
        console.print(f'[i]{__copyright__}[/i]')
        console.print(_('Licensed under the terms of the {license}.').format(license=__license__), end='\n')

    @staticmethod
    def print_disclaimer():
        console.print(GradientColor.gen_gradient_text(
            _('All use of this software and its consequences are the sole responsibility of the user. The developer is not responsible for any use or its consequences.'),
            gradient_color=GradientColor.BLUE2PURPLE_14)
        )

    @staticmethod
    def suitable_units_display(number: Union[int, float], unit=None, mebibyte=False) -> str:
        result: dict = MetaData.__determine_suitable_units(number, unit, mebibyte)
        return result.get('number') + result.get('unit')

    @staticmethod
    def __determine_suitable_units(number, unit=None, mebibyte=False) -> dict:
        if mebibyte:
            units = ['B', 'KiB', 'MiB', 'GiB', 'TiB', 'PiB']  # 二进制单位。
            base = 1024
        else:
            units = ['B', 'KB', 'MB', 'GB', 'TB', 'PB']  # 十进制单位。
            base = 1000

        if unit in units:  # 如果指定了单位,直接计算。
            index = units.index(unit)
            value = number / (base ** index)
            return {'number': '{:.2f}'.format(value), 'unit': unit}

        else:  # 否则自动计算最合适的单位。
            values = [number]
            for i in range(len(units) - 1):
                if values[i] >= base:
                    values.append(values[i] / base)
                else:
                    break
            return {
                'number': '{:.2f}'.format(values[-1]),
                'unit': units[len(values) - 1]
            }

    @staticmethod
    def qr_terminal_str(str_obj: str, version: int = 1, render: Callable = QrcodeRender.render_2by1) -> str:
        qr = qrcode.QRCode(version)
        qr.add_data(str_obj)
        qr.make()
        qr_row: int = len(qr.modules) + 2
        qr_col: int = len(qr.modules[0]) + 2
        qr_map: list = [[False for __ in range(qr_col)] for __ in range(qr_row)]
        for row_id, row in enumerate(qr.modules):
            for col_id, pixel in enumerate(row):
                qr_map[row_id + 1][col_id + 1] = pixel
        return render(qr_map)
