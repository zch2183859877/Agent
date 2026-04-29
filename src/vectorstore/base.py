"""向量存储基类"""

from abc import ABC, abstractmethod
from typing import List, Dict, Any, Optional
from dataclasses import dataclass


@dataclass
class Document:
    """文档数据结构"""
    content: str
    metadata: Dict[str, Any]
    doc_id: Optional[str] = None


@dataclass
class SearchResult:
    """搜索结果"""
    document: Document
    score: float


class BaseVectorStore(ABC):
    """向量存储基类"""

    @abstractmethod
    async def add_documents(self, documents: List[Document]) -> List[str]:
        """添加文档到向量存储

        Args:
            documents: 文档列表

        Returns:
            添加的文档 ID 列表
        """
        pass

    @abstractmethod
    async def search(
        self,
        query: str,
        top_k: int = 5,
        filter_metadata: Optional[Dict[str, Any]] = None
    ) -> List[SearchResult]:
        """相似性搜索

        Args:
            query: 查询文本
            top_k: 返回结果数量
            filter_metadata: 元数据过滤条件

        Returns:
            搜索结果列表
        """
        pass

    @abstractmethod
    async def delete_documents(self, doc_ids: List[str]) -> bool:
        """删除文档

        Args:
            doc_ids: 文档 ID 列表

        Returns:
            是否删除成功
        """
        pass

    @abstractmethod
    async def update_document(self, doc_id: str, document: Document) -> bool:
        """更新文档

        Args:
            doc_id: 文档 ID
            document: 新文档内容

        Returns:
            是否更新成功
        """
        pass

    @abstractmethod
    async def get_document(self, doc_id: str) -> Optional[Document]:
        """获取文档

        Args:
            doc_id: 文档 ID

        Returns:
            文档对象，不存在返回 None
        """
        pass

    @abstractmethod
    async def list_documents(
        self,
        filter_metadata: Optional[Dict[str, Any]] = None,
        limit: int = 100,
        offset: int = 0
    ) -> List[Document]:
        """列出文档

        Args:
            filter_metadata: 元数据过滤条件
            limit: 返回数量限制
            offset: 偏移量

        Returns:
            文档列表
        """
        pass

    @abstractmethod
    async def count(self, filter_metadata: Optional[Dict[str, Any]] = None) -> int:
        """统计文档数量

        Args:
            filter_metadata: 元数据过滤条件

        Returns:
            文档数量
        """
        pass

    @abstractmethod
    async def clear(self) -> bool:
        """清空所有文档

        Returns:
            是否清空成功
        """
        pass
