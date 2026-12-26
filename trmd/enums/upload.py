# coding=UTF-8
# Author:Gentlesprite
# Software:PyCharm
# File:upload.py


class UploadStatus:
    PENDING: str = 'pending'
    UPLOADING: str = 'uploading'
    SUCCESS: str = 'success'
    FAILURE: str = 'failure'
    SENT: str = 'sent'
    CANCELLED: str = 'cancelled'
