# coding=UTF-8
# Author:Gentlesprite
# Software:PyCharm
# File:base.py
from abc import (
    ABC,
    abstractmethod
)
from dataclasses import dataclass
from typing import (
    Union,
    List,
    Dict
)


class StorageType:
    """数据库记录的类型。"""
    DOWNLOAD: str = 'download'  # 下载记录。
    UPLOAD: str = 'upload'  # 上传记录。


@dataclass
class TRMDStorage:
    """网页面板的下载/上传记录,字段与数据库列一一对应。"""
    storage_type: str = StorageType.DOWNLOAD  # 记录类型,download为下载记录,upload为上传记录。
    chat_id: Union[str, int, None] = None  # 频道ID,下载记录为来源频道,上传记录为目标频道。
    chat_name: str = ''  # 频道标题,为空时由展示方回退为频道ID。
    message_id: Union[int, None] = None  # 消息ID,上传记录可为空。
    file_name: str = ''  # 文件名。
    file_path: str = ''  # 文件的保存路径,读取记录时会实时校验该路径是否还存在。
    file_size: int = 0  # 文件大小,单位为字节。
    file_type: str = ''  # 媒体类型,如video、photo。
    status: str = ''  # 终态,success为成功,skip为跳过,failure为失败。
    error_msg: str = ''  # 失败原因,非失败记录为空。
    link: str = ''  # 下载链接,上传记录可为空。
    create_time: int = 0  # 创建时间,unix时间戳,单位为秒。
    finish_time: int = 0  # 完成时间,unix时间戳,单位为秒。
    storage_id: Union[int, None] = None  # 数据库自增ID,写入成功后回填。


class StorageDatabase(ABC):
    """网页下载/上传记录数据库的抽象类。

    后续更换数据库时新增一个实现类并调整build_storage_database的返回值即可,
    下载器、上传器与网页面板无需任何改动。
    """

    @abstractmethod
    async def open(self) -> bool:
        """打开数据库并建表。

        Returns:
            bool: 成功返回True;失败时只记日志,记录功能不可用,但不影响下载与上传。
        """
        raise NotImplementedError

    @abstractmethod
    async def close(self) -> None:
        """关闭数据库。"""
        raise NotImplementedError

    @abstractmethod
    async def add_storage(self, storage: TRMDStorage) -> bool:
        """写入一条记录。

        Args:
            storage: 待写入的记录,写入成功后回填storage_id。

        Returns:
            bool: 成功返回True;失败只记日志,不影响主流程。
        """
        raise NotImplementedError

    @abstractmethod
    async def get_storages(
            self,
            storage_type: Union[str, None] = None
    ) -> List[TRMDStorage]:
        """读取记录,并按需先做一次文件存在性校验。

        校验由实现内部完成:只stat各父目录,mtime没变的目录不再逐个stat其中的文件,
        阻塞的stat全部放到线程池执行,事件循环不卡;目录极度分散时按内部闸门限流。
        因此读取成本不随记录数线性增长,磁盘IO被压到最低。
        返回全部仍存在的记录;按频道分组的分页由前端完成,故此处不做条数截断。

        Args:
            storage_type: 记录类型,为空时返回全部记录。

        Returns:
            List[TRMDStorage]: 文件仍存在的记录,按写入时间从新到旧排列。
        """
        raise NotImplementedError

    @abstractmethod
    async def update_chat_names(self, chat_names: Dict[str, str]) -> bool:
        """按频道ID批量补全频道标题,返回是否成功。

        读取记录时若ChatInfo缓存已被其他流程补齐,把标题写回库,
        避免写入时缓存未命中的历史记录永远只显示频道ID。

        Args:
            chat_names: 频道ID -> 频道标题,只补全库中标题为空的记录。
        """
        raise NotImplementedError
