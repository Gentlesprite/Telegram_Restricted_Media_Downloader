# coding=UTF-8
# Author:Gentlesprite
# Software:PyCharm
# File:__init__.py
from .base import KeyboardBase
from .choice_export_table_button import ChoiceExportTableButton
from .toggle_setting_button import ToggleSettingButton
from .toggle_upload_setting_button import ToggleUploadSettingButton
from .toggle_download_setting_button import ToggleDownloadSettingButton
from .toggle_forward_setting_button import ToggleForwardSettingButton
from .toggle_download_chat_type_filter_button import ToggleDownloadChatTypeFilterButton
from .toggle_table_button import ToggleTableButton
from .back_table_button import BackTableButton
from .task_assign_button import TaskAssignButton
from .restrict_forward_button import RestrictForwardButton
from .single_button import SingleButton
from .download_chat_filter_button import DownloadChatFilterButton
from .topic_filter_button import TopicFilterButton
from .topic_page_menu_button import TopicPageMenuButton
from .filter_date_range_button import FilterDateRangeButton
from .calendar_keyboard import CalendarKeyboard
from .year_keyboard import YearKeyboard
from .month_keyboard import MonthKeyboard
from .time_keyboard import TimeKeyboard
from .keyword_filter_button import KeywordFilterButton


class KeyboardMethods(
    KeyboardBase,
    ChoiceExportTableButton,
    ToggleSettingButton,
    ToggleUploadSettingButton,
    ToggleDownloadSettingButton,
    ToggleForwardSettingButton,
    ToggleDownloadChatTypeFilterButton,
    ToggleTableButton,
    BackTableButton,
    TaskAssignButton,
    RestrictForwardButton,
    SingleButton,
    DownloadChatFilterButton,
    TopicFilterButton,
    TopicPageMenuButton,
    FilterDateRangeButton,
    CalendarKeyboard,
    YearKeyboard,
    MonthKeyboard,
    TimeKeyboard,
    KeywordFilterButton,
):
    pass
