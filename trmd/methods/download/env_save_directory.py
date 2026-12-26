# coding=UTF-8
# Author:Gentlesprite
# Software:PyCharm
# File:env_save_directory.py
import pyrogram

from trmd.utils import get_message_dtype
from trmd.path_tool import validate_title
from trmd.enums import SaveDirectoryPrefix


class EnvSaveDirectory:
    def env_save_directory(
            self,
            message: pyrogram.types.Message
    ) -> str:
        save_directory = self.user_config.save_directory
        for placeholder in SaveDirectoryPrefix():
            if placeholder in save_directory:
                if placeholder == SaveDirectoryPrefix.CHAT_ID:
                    save_directory = save_directory.replace(
                        placeholder,
                        str(getattr(getattr(message, 'chat'), 'id', 'UNKNOWN_CHAT_ID'))
                    )
                if placeholder == SaveDirectoryPrefix.CHAT_NAME:
                    save_directory = save_directory.replace(
                        placeholder,
                        validate_title(str(getattr(getattr(message, 'chat'), 'full_name', 'UNKNOWN_CHAT_NAME')))
                    )
                if placeholder == SaveDirectoryPrefix.MIME_TYPE:
                    dtype: str = get_message_dtype(message, self.user_config.download_type)
                    if dtype:
                        save_directory = save_directory.replace(placeholder, dtype)
                if placeholder in (SaveDirectoryPrefix.MESSAGE_ID, SaveDirectoryPrefix.MESSAGE_ID_WITH_ENTITIES):
                    media_group_id = getattr(message, 'media_group_id', None)
                    if media_group_id:
                        group_ids = self.media_group_ids_cache.get(media_group_id)
                        group_range = f'{min(group_ids)}-{max(group_ids)}' if group_ids else None
                        save_directory = save_directory.replace(
                            placeholder, group_range if group_range else str(media_group_id))
                    else:
                        save_directory = save_directory.replace(
                            placeholder,
                            str(getattr(message, 'id', 'UNKNOWN_MESSAGE_ID'))
                        )
        return save_directory
