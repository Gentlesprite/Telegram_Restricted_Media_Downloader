# coding=UTF-8
# Author:Gentlesprite
# Software:PyCharm
# File:check_number_pair.py
from typing import Union

from trmd.language import _


class CheckNumberPair:
    @staticmethod
    def _check_number_pair(
            values: Union[dict, None],
            lower: int,
            upper: Union[int, None],
            name: str,
            range_text: str,
            error_parts: list
    ) -> Union[dict, None]:
        """校验一组下载/上传数值是否合法,不合法时把失败原因追加到error_parts。

        Args:
            values: 形如{'download': int, 'upload': int}的取值;None表示本次不修改。
            lower: 允许的下限(含)。
            upper: 允许的上限(含);None表示不限制上限。
            name: 配置项名称,用于拼装失败原因。
            range_text: 超出范围时的提示语。
            error_parts: 失败原因收集列表。

        Returns:
            dict | None: 校验通过时的规范化取值;本次不修改或校验失败时为None。
        """
        if values is None:
            return None
        try:
            result: dict = {'download': int(values.get('download')), 'upload': int(values.get('upload'))}
        except (AttributeError, TypeError, ValueError):
            error_parts.append(_('{name} must be an integer.').format(name=name))
            return None
        if result['download'] < lower or result['upload'] < lower:
            error_parts.append(range_text.format(name=name))
            return None
        if upper is not None and (result['download'] > upper or result['upload'] > upper):
            error_parts.append(range_text.format(name=name))
            return None
        return result
