# coding=UTF-8
# Author:Gentlesprite
# Software:PyCharm
# File:make_qr_svg.py
import io

from trmd.enums import WebLoginError
from trmd.methods.web_server.login_error import LoginError


class MakeQrSvg:
    @staticmethod
    def make_qr_svg(url: str) -> str:
        """把登录链接渲染成SVG字符串,前端直接内嵌显示。"""
        try:
            import qrcode
            import qrcode.image.svg

            image = qrcode.make(
                url,
                image_factory=qrcode.image.svg.SvgPathImage,
                box_size=10,
                border=2
            )
            stream = io.BytesIO()
            image.save(stream)
            return stream.getvalue().decode('UTF-8')
        except Exception as e:  # noqa: BLE001.
            raise LoginError(WebLoginError.QR_FAILED) from e
