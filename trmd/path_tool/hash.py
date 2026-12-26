# coding=UTF-8
# Author:Gentlesprite
# Software:PyCharm
# File:hash.py
import hashlib

from typing import Union

from trmd import log
from trmd.language import _


def calc_sha256(file_path, chunk_size=8192) -> Union[str, None]:
    sha256_hash = hashlib.sha256()

    try:
        with open(file_path, 'rb') as f:
            while True:
                chunk = f.read(chunk_size)
                if not chunk:
                    break
                sha256_hash.update(chunk)
        return sha256_hash.hexdigest()
    except PermissionError as e:
        log.error(_('Insufficient permission to calculate file SHA256 due to "{error}"').format(
            error=e
        ))
    except Exception as e:
        log.exception(_('Failed to calculate file SHA256 due to "{error}"').format(error=e))
