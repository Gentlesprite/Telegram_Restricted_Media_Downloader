# coding=UTF-8
# Author:Gentlesprite
# Software:PyCharm
# File:build_info.py
import os
import subprocess

from trmd.language import _
from trmd.logger import log
from trmd.constants import __version__, PROJECT_PATH


def get_commit_hash():
    env_commit = os.environ.get('TRMD_COMMIT_HASH')
    if env_commit:
        log.debug(_('Commit hash from environment variable TRMD_COMMIT_HASH: {commit_hash}.').format(
            commit_hash=env_commit
        ))
        return env_commit
    if os.path.isdir(os.path.join(PROJECT_PATH, '.git')):
        try:
            completed = subprocess.run(
                ['git', 'rev-parse', '--short', 'HEAD'],
                cwd=PROJECT_PATH,
                capture_output=True,
                text=True
            )
            if completed.returncode == 0 and completed.stdout.strip():
                commit_hash: str = completed.stdout.strip()
                log.debug(_('Commit hash from git: {commit_hash}.').format(commit_hash=commit_hash))
                return commit_hash
        except Exception as e:
            log.debug(_('Failed to get commit hash due to "{error}"').format(error=e))
    return None


def get_build_time():
    env_build_time = os.environ.get('TRMD_BUILD_TIME')
    if env_build_time:
        log.debug(_('Build time from environment variable TRMD_BUILD_TIME: {build_time}.').format(
            build_time=env_build_time
        ))
        return env_build_time
    return None


COMMIT = get_commit_hash()
BUILD_TIME = get_build_time()
BUILD_META: str = '.'.join(part for part in (COMMIT, BUILD_TIME) if part)
VERSION_SEMVER = f'{__version__}+{BUILD_META}' if BUILD_META else __version__
VERSION_WITH_COMMIT = f'{__version__}+{COMMIT}' if COMMIT else __version__
