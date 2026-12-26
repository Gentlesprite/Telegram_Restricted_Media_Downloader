# coding=UTF-8
# Author:Gentlesprite
# Software:PyCharm
# File:get_video_info.py
from typing import Union, Dict

from pymediainfo import MediaInfo

from trmd import log
from trmd.language import _


class GetVideoInfo:
    @staticmethod
    def get_video_info(video_path: str) -> Union[Dict[str, int], None]:
        try:
            media_info = MediaInfo.parse(video_path)
            video_track = media_info.video_tracks[0]
            meta = {
                'width': video_track.width,
                'height': video_track.height,
                'duration': round(video_track.duration / 1000)
            }
            if all(meta.values()):
                return meta
        except Exception as e:
            log.error(_('Failed to get video metadata due to "{error}"').format(error=e))
