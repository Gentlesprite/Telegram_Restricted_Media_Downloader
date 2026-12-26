# coding=UTF-8
# Author:Gentlesprite
# Software:PyCharm
# File:bot.py
from typing import List, Tuple

from trmd.language import _


class NoticeType:
    DOWNLOAD: str = 'download'  # 下载。
    UPLOAD: str = 'upload'  # 上传。
    FORWARD: str = 'forward'  # 转发。

    def __iter__(self):
        for key, value in vars(self.__class__).items():
            if not key.startswith('_') and not callable(value):  # 排除特殊方法和属性。
                yield value


class CalenderKeyboard:
    START_TIME_BUTTON: str = 'start time button'
    END_TIME_BUTTON: str = 'end time button'


class Emoji:
    SEARCH: Tuple[str, str] = ('🔎', '🔍')
    HOURGLASS: Tuple[str, str] = ('⏳', '⌛')


class BotCommandText:
    HELP: tuple = ('help', _('Show available commands.\n`/help`'))
    DOWNLOAD: tuple = (
        'download',
        _('Assign a new download task (see the manual for multiple usages).\n`/download https://t.me/x/x start_id end_id`'))
    TABLE: tuple = ('table', _('View or export current download and upload statistics.\n`/table`'))
    FORWARD: tuple = ('forward',
                      _('Forward from channel A to channel B, start ID and end ID.\n`/forward https://t.me/A https://t.me/B 1 100`'))
    EXIT: tuple = ('exit', _('Exit the software.\n`/exit`'))
    LISTEN_DOWNLOAD: tuple = ('listen_download',
                              _('Listen to the latest messages (any message) of the specified channel for downloading.\n`/listen_download https://t.me/A https://t.me/B https://t.me/n`'))
    LISTEN_FORWARD: tuple = (
        'listen_forward',
        _('Listen to the latest messages (any message) of the specified channel for forwarding.\n`/listen_forward origin_channel target_channel`'))
    LISTEN_INFO: tuple = ('listen_info', _('View created listen information.\n`/listen_info`'))
    UPLOAD: tuple = ('upload', _('Upload a local file to the specified channel.\n`/upload local_file target_channel`'))
    UPLOAD_R: tuple = ('upload_r',
                       _('Recursively upload a folder (including subfolders) to the specified channel.\n`/upload_r local_folder target_channel`'))
    DOWNLOAD_CHAT: tuple = ('download_chat',
                            _('Get all content of the specified channel (supports custom filtering).\n`/download_chat channel_link`'))
    AUTH: tuple = ('auth',
                   _('Add/remove/view users authorized to use the bot, supporting user ID or @username.\n`/auth` or `/auth 1234567890` or `/auth @username`'))

    @staticmethod
    def with_description(text: tuple) -> str:
        return f'/{text[0]} - {text[1]}'

    def __iter__(self):
        for key, value in vars(self.__class__).items():
            if not key.startswith('_') and not callable(value):  # 排除特殊方法和属性。
                yield value

    @staticmethod
    def commands() -> List[str]:
        return [i[0] for i in BotCommandText()]

    @staticmethod
    def commands_with_prefix() -> List[str]:
        return [f'/{i}' for i in BotCommandText.commands()]


class BotCallbackText:
    NULL: str = 'null'
    PAY: str = 'pay'
    LINK_TABLE: str = 'link_table'
    COUNT_TABLE: str = 'count_table'
    UPLOAD_TABLE: str = 'upload_table'
    BACK_HELP: str = 'back_help'
    BACK_TABLE: str = 'back_table'
    NOTICE: str = 'notice'
    DOWNLOAD: str = 'download'
    DOWNLOAD_UPLOAD: str = 'download_upload'
    REMOVE_LISTEN_DOWNLOAD: str = 'rld'
    REMOVE_LISTEN_FORWARD: str = 'rlf'
    REMOVE_AUTH_USER: str = 'remove_auth'
    LOOKUP_LISTEN_INFO: str = 'lookup_listen_info'
    LOOKUP_AUTH_INFO: str = 'lookup_auth_info'
    AUTH: str = 'auth'
    CANCEL_AUTH_INPUT: str = 'cancel_auth_input'
    EXPORT_LINK_TABLE: str = 'export_link_table'
    EXPORT_COUNT_TABLE: str = 'export_count_table'
    EXPORT_UPLOAD_TABLE: str = 'export_upload_table'
    TOGGLE_LINK_TABLE: str = 'toggle_link_table'
    TOGGLE_COUNT_TABLE: str = 'toggle_count_table'
    TOGGLE_UPLOAD_TABLE: str = 'toggle_upload_table'
    TOGGLE_FORWARD_VIDEO: str = 'toggle_forward_video'
    TOGGLE_FORWARD_PHOTO: str = 'toggle_forward_photo'
    TOGGLE_FORWARD_AUDIO: str = 'toggle_forward_audio'
    TOGGLE_FORWARD_VOICE: str = 'toggle_forward_voice'
    TOGGLE_FORWARD_ANIMATION: str = 'toggle_forward_animation'
    TOGGLE_FORWARD_DOCUMENT: str = 'toggle_forward_document'
    TOGGLE_FORWARD_TEXT: str = 'toggle_forward_text'
    TOGGLE_FORWARD_VIDEO_NOTE: str = 'toggle_forward_video_note'
    TOGGLE_FORWARD_LIVE_PHOTO: str = 'toggle_forward_live_photo'
    TOGGLE_DOWNLOAD_VIDEO: str = 'toggle_download_video'
    TOGGLE_DOWNLOAD_PHOTO: str = 'toggle_download_photo'
    TOGGLE_DOWNLOAD_AUDIO: str = 'toggle_download_audio'
    TOGGLE_DOWNLOAD_VOICE: str = 'toggle_download_voice'
    TOGGLE_DOWNLOAD_ANIMATION: str = 'toggle_download_animation'
    TOGGLE_DOWNLOAD_DOCUMENT: str = 'toggle_download_document'
    TOGGLE_DOWNLOAD_VIDEO_NOTE: str = 'toggle_download_video_note'
    TOGGLE_DOWNLOAD_LIVE_PHOTO: str = 'toggle_download_live_photo'
    EXPORT_TABLE: str = 'export_table'
    SHUTDOWN: str = 'shutdown'
    SETTING: str = 'setting'
    UPLOAD_SETTING: str = 'upload_setting'
    DOWNLOAD_SETTING: str = 'download_setting'
    FORWARD_SETTING: str = 'forward_setting'
    UPLOAD_DOWNLOAD: str = 'upload_download'
    UPLOAD_DOWNLOAD_DELETE: str = 'upload_download_delete'
    DOWNLOAD_CHAT_ID: str = 'download_chat_id'
    DOWNLOAD_CHAT_ID_CANCEL: str = 'download_chat_id_cancel'
    DOWNLOAD_CHAT_FILTER: str = 'download_chat_filter'
    DOWNLOAD_CHAT_DATE_FILTER: str = 'download_chat_date_filter'
    CANCEL_AND_RETURN: str = 'cancel_and_return'
    DOWNLOAD_CHAT_DTYPE_FILTER: str = 'download_chat_dtype_filter'
    DOWNLOAD_CHAT_KEYWORD_FILTER: str = 'download_chat_keyword_filter'
    DOWNLOAD_CHAT_TOPIC_FILTER: str = 'download_chat_topic_filter'
    TOPIC_ENABLE_ALL: str = 'topic_enable_all'
    TOPIC_DISABLE_ALL: str = 'topic_disable_all'
    TOGGLE_DOWNLOAD_CHAT_DTYPE_VIDEO: str = 'toggle_download_chat_video'
    TOGGLE_DOWNLOAD_CHAT_DTYPE_PHOTO: str = 'toggle_download_chat_photo'
    TOGGLE_DOWNLOAD_CHAT_DTYPE_AUDIO: str = 'toggle_download_chat_audio'
    TOGGLE_DOWNLOAD_CHAT_DTYPE_VOICE: str = 'toggle_download_chat_voice'
    TOGGLE_DOWNLOAD_CHAT_DTYPE_ANIMATION: str = 'toggle_download_chat_animation'
    TOGGLE_DOWNLOAD_CHAT_DTYPE_DOCUMENT: str = 'toggle_download_chat_document'
    TOGGLE_DOWNLOAD_CHAT_DTYPE_VIDEO_NOTE: str = 'toggle_download_chat_video_note'
    TOGGLE_DOWNLOAD_CHAT_DTYPE_LIVE_PHOTO: str = 'toggle_download_chat_live_photo'
    TOGGLE_DOWNLOAD_CHAT_COMMENT: str = 'toggle_download_chat_comment'
    TOGGLE_MATCH_FILE_NAME: str = 'toggle_match_file_name'
    TOGGLE_CASE_SENSITIVE: str = 'toggle_case_sensitive'
    TOGGLE_MATCH_CAPTION: str = 'toggle_match_caption'
    CALENDAR_CONFIRM: str = 'calendar_confirm'
    FILTER_START_DATE: str = 'filter_start_date'
    FILTER_END_DATE: str = 'filter_end_date'
    DROP_KEYWORD: str = 'drop_keyword'
    IGNORE_KEYWORD: str = 'ignore_keyword'
    CONFIRM_KEYWORD: str = 'confirm_keyword'
    CANCEL_KEYWORD_INPUT: str = 'cancel_keyword_input'
    COMMAND_DOWNLOAD: str = 'cmd_download'
    COMMAND_UPLOAD: str = 'cmd_upload'
    COMMAND_UPLOAD_R: str = 'cmd_upload_r'
    COMMAND_DOWNLOAD_CHAT: str = 'cmd_download_chat'
    COMMAND_FORWARD: str = 'cmd_forward'
    MENU_DOWNLOAD: str = 'menu_download'
    MENU_LISTEN: str = 'menu_listen'
    MENU_UPLOAD: str = 'menu_upload'
    MENU_AUTH: str = 'menu_auth'
    VIEW_AUTH_LIST: str = 'view_auth_list'
    MENU_BACK: str = 'menu_back'
    LISTEN_DOWNLOAD_BTN: str = 'cmd_listen_download'
    LISTEN_FORWARD_BTN: str = 'cmd_listen_forward'

    def __iter__(self):
        for key, value in vars(self.__class__).items():
            if not key.startswith('__') and not callable(value):  # 排除特殊方法和属性。
                yield value


class BotCallbackPrefix:
    """回调数据的固定前缀,其后拼接动态参数(日期、年份、关键词等)。

    与BotCallbackText的区别在于这些值只做前缀匹配,实际回调数据还会追加参数,
    压缩回调数据时同样以此为准,避免出现两处硬编码不一致。
    """
    TIME_INC: str = 'time_inc_'
    TIME_DEC: str = 'time_dec_'
    SET_TIME: str = 'set_time_'
    SET_SPECIFIC_TIME: str = 'set_specific_time_'
    ADJUST_STEP: str = 'adjust_step_'
    SELECT_YEAR: str = 'select_year_'
    SET_YEAR: str = 'set_year_'
    SELECT_MONTH: str = 'select_month_'
    SET_MONTH: str = 'set_month_'
    DROP_KEYWORD: str = 'drop_keyword_'
    IGNORE_KEYWORD: str = 'ignore_keyword'
    TOGGLE_TOPIC: str = 'toggle_topic_'
    TOPIC_PAGE: str = 'topic_page_'
    TOPIC_RANGE: str = 'topic_range_'

    def __iter__(self):
        for key, value in vars(self.__class__).items():
            if not key.startswith('__') and not callable(value):  # 排除特殊方法和属性。
                yield value


class BotStepKeyword:
    LINK: str = 'link'
    PATH: str = 'path'
    TARGET: str = 'target'
    ORIGIN: str = 'origin'
    START_ID: str = 'start_id'
    END_ID: str = 'end_id'


class BotStepText:
    DOWNLOAD_LINK: tuple = (BotStepKeyword.LINK, _('⬇️Please send the link to download'))
    DOWNLOAD_CHAT_LINK: tuple = (BotStepKeyword.LINK, _('💬Please send the channel link to download'))
    UPLOAD_PATH: tuple = (BotStepKeyword.PATH, _('📤Please send the local file path to upload'))
    UPLOAD_TARGET: tuple = (BotStepKeyword.TARGET, _('📤Please send the target channel link to upload to'))
    UPLOAD_R_PATH: tuple = (BotStepKeyword.PATH, _('📁Please send the local folder path to upload'))
    UPLOAD_R_TARGET: tuple = (BotStepKeyword.TARGET, _('📁Please send the target channel link to upload to'))
    FORWARD_ORIGIN: tuple = (BotStepKeyword.ORIGIN, _('↗️Please send the source channel link'))
    FORWARD_TARGET: tuple = (BotStepKeyword.TARGET, _('↗️Please send the target channel link to forward to'))
    FORWARD_START_ID: tuple = (BotStepKeyword.START_ID, _('↗️Please send the start message ID (number)'))
    FORWARD_END_ID: tuple = (BotStepKeyword.END_ID, _('↗️Please send the end message ID (number)'))
    LISTEN_DOWNLOAD_ORIGIN: tuple = (BotStepKeyword.ORIGIN, _('🕵️Please send the channel link to listen and download'))
    LISTEN_FORWARD_ORIGIN: tuple = (BotStepKeyword.ORIGIN, _('📲Please send the channel link to listen'))
    LISTEN_FORWARD_TARGET: tuple = (BotStepKeyword.TARGET, _('📲Please send the target channel link to forward to'))


class BotMessage:
    RIGHT: str = _('✅The following links have created download tasks:\n')
    INVALID: str = _('🚫The following links are invalid and have been removed:\n')
    TASK_ASSIGN: str = _('🌟Task assigned.')
    TOO_MANY_MESSAGE: str = _('⚠️Message too long, will not display each item this time.')
    TOO_MANY_INVALID_DOWNLOAD_MESSAGE: str = _(
        '⚠️{count} messages were skipped for download because they are invalid; too many to list individually.')
    TOO_MANY_INVALID_FORWARD_MESSAGE: str = _(
        '⚠️{count} messages were skipped for forwarding because they no longer exist; too many to list individually.')


class BotButton:
    GITHUB: str = '📦GitHub'
    SUBSCRIBE_CHANNEL: str = _('📌Subscribe channel')
    VIDEO_TUTORIAL: str = _('🎬Video tutorial')
    PROXY_SELLER: str = _('🛒Buy proxy')
    PAY: str = _('💰Support author')
    OPEN_NOTICE: str = _('💬Startup notice|Disabled ❌')
    CLOSE_NOTICE: str = _('💬Startup notice|Enabled ✅')
    LINK_TABLE: str = _('🔗Link statistics')
    COUNT_TABLE: str = _('➕Count statistics')
    UPLOAD_TABLE: str = _('📤Upload statistics')
    HELP_PAGE: str = _('🛎️Help page')
    CLICK_VIEW: str = _('🖱Click to view')
    CLICK_DOWNLOAD: str = _('🖱Click to download')
    DOWNLOAD: str = _('⬇️Download')
    DOWNLOAD_UPLOAD: str = _('↕️Download then upload')
    TASK_ASSIGN: str = _('🌟Task assigned')
    RETRIEVE_MESSAGE: str = _('🔎Retrieving messages')
    RETRIEVE_COMMENT: str = _('🔎Retrieving comments')
    ASSIGNING_TASK: str = _('🚛Assigning tasks')
    DOWNLOAD_TASK_DOING: str = _('⬇️Download task in progress')
    DOWNLOAD_TASK_DONE: str = _('✅Download task completed')
    TASK_CANCEL: str = _('🗑️Task cancelled')
    EXECUTE_TASK: str = _('▶️Execute task')
    CANCEL_TASK: str = _('⏹️Cancel task')
    OK: str = _('✅OK')
    CANCEL: str = _('❌Cancel')
    DROP: str = _('🗑️Remove')
    REMOVE_AUTH: str = _('🗑️Remove authorization')
    IGNORE: str = _('👁️‍🗨️Ignore')
    RETURN: str = _('🔙Back')
    CONFIRM_AND_RETURN: str = _('✅Confirm and back')
    CANCEL_AND_RETURN: str = _('↩️Cancel and back')
    LOOKUP_LISTEN_INFO: str = _('🔍View listening info')
    LOOKUP_AUTH_INFO: str = _('🔍View authorized users')
    AUTH: str = _('🔑Add/remove authorized users')
    VIEW_AUTH_LIST: str = _('👥View authorization list')
    EXPORT_TABLE: str = _('📊Export table')
    RESELECT: str = _('🔄Reselect')
    SETTING: str = _('⚙️Settings')
    MENU_DOWNLOAD: str = _('📁Download')
    MENU_LISTEN: str = _('🕵️Listen')
    MENU_UPLOAD: str = _('📤Upload')
    DOWNLOAD_MENU_TITLE: str = _('⬇️Create 「download」 task')
    LISTEN_MENU_TITLE: str = _('🕵️Create 「listen」 task')
    UPLOAD_MENU_TITLE: str = _('📤Create 「upload」 task')
    AUTH_MENU: str = _('🔐Authorized users')
    LISTEN_DOWNLOAD_BTN: str = _('🕵️Listen & download')
    LISTEN_FORWARD_BTN: str = _('📲Listen & forward')
    OPEN_LINK_TABLE: str = _('📊Export link table|Disabled ❌')
    CLOSE_LINK_TABLE: str = _('📊Export link table|Enabled ✅')
    OPEN_COUNT_TABLE: str = _('📊Export count table|Disabled ❌')
    CLOSE_COUNT_TABLE: str = _('📊Export count table|Enabled ✅')
    OPEN_UPLOAD_TABLE: str = _('📊Export upload table|Disabled ❌')
    CLOSE_UPLOAD_TABLE: str = _('📊Export upload table|Enabled ✅')
    OPEN_EXIT_SHUTDOWN: str = _('⏻Shut down on exit|Disabled ❌')
    CLOSE_EXIT_SHUTDOWN: str = _('⏻Shut down on exit|Enabled ✅')
    ALREADY_REMOVE: str = _('✅Removed')
    EXPORT_TABLE_SETTING: str = _('📊Export table settings')
    FORWARD_SETTING: str = _('↗️Forward type settings')
    DOWNLOAD_SETTING: str = _('📥Download type settings')
    UPLOAD_SETTING: str = _('📤Upload behavior settings')
    OPEN_UPLOAD_DOWNLOAD: str = _('Upload after download|Disabled ❌')
    CLOSE_UPLOAD_DOWNLOAD: str = _('Upload after download|Enabled ✅')
    OPEN_UPLOAD_DOWNLOAD_DELETE: str = _('Current|Keep local files 📚')
    CLOSE_UPLOAD_DOWNLOAD_DELETE: str = _('Current|Delete local files 🗑')
    VIDEO_ON: str = _('🎬Video ✅')
    PHOTO_ON: str = _('🖼️Photo ✅')
    AUDIO_ON: str = _('🎵Audio ✅')
    VOICE_ON: str = _('🎤Voice ✅')
    ANIMATION_ON: str = '🎨GIF ✅'
    DOCUMENT_ON: str = _('📄Document ✅')
    TEXT_ON: str = _('💬Text message ✅')
    VIDEO_NOTE_ON: str = _('📹Video note ✅')
    LIVE_PHOTO_ON: str = _('📸Live photo ✅')
    VIDEO_OFF: str = _('🎬Video ❌')
    PHOTO_OFF: str = _('🖼️Photo ❌')
    AUDIO_OFF: str = _('🎵Audio ❌')
    VOICE_OFF: str = _('🎤Voice ❌')
    ANIMATION_OFF: str = '🎨GIF ❌'
    DOCUMENT_OFF: str = _('📄Document ❌')
    TEXT_OFF: str = _('💬Text message ❌')
    VIDEO_NOTE_OFF: str = _('📹Video note ❌')
    LIVE_PHOTO_OFF: str = _('📸Live photo ❌')
    DATE_RANGE_SETTING: str = _('📅Set date range')
    SELECT_START_DATE: str = _('⏮️Select start date')
    SELECT_END_DATE: str = _('⏭️Select end date')
    INPUT_KEYWORD: str = _('⌨️Please send me a keyword')
    DOWNLOAD_DTYPE_SETTING: str = _('📝Set download type')
    KEYWORD_FILTER_SETTING: str = _('🔑Set matching keyword')
    TOPIC_SETTING: str = _('🗂️Include topic')
    ENABLE_ALL: str = _('✅Enable all')
    DISABLE_ALL: str = _('❌Disable all')
    TOPIC_PREV_PAGE: str = _('⬅️Previous page')
    TOPIC_NEXT_PAGE: str = _('Next page➡️')
    TOPIC_PAGE_INFO: str = '📄{page}/{total}'
    TOPIC_BACK_TO_TOP: str = _('🔝Back to top')
    CONFIRM_KEYWORD: str = _('✅Confirm keyword')
    INCLUDE_COMMENT: str = _('✅Include comments')
    EXCLUDE_COMMENT: str = _('❌Include comments')
    MATCH_FILE_NAME: str = _('Current|File name included in matching ✅')
    NOT_MATCH_FILE_NAME: str = _('Current|File name not included in matching ❌')
    CASE_SENSITIVE: str = _('Current|Case sensitive ✅')
    NOT_CASE_SENSITIVE: str = _('Current|Case insensitive ❌')
    MATCH_CAPTION: str = _('Current|Caption included in matching ✅')
    NOT_MATCH_CAPTION: str = _('Current|Caption not included in matching ❌')
    CMD_DOWNLOAD: str = _('⬇️Download')
    CMD_UPLOAD: str = _('📤Upload')
    CMD_UPLOAD_R: str = _('📁Upload recursively')
    CMD_DOWNLOAD_CHAT: str = _('💬Download channel')
    CMD_FORWARD: str = _('↗️Forward')
