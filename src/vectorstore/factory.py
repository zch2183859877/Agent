"""向量存储工厂"""

from typing import Union
from loguru import logger

from .base import BaseVectorStore
from .chroma_store import ChromaVectorStore
from .faiss_store import FAISSVectorStore
from config.settings import vector_db_config


class VectorStoreFactory:
    """向量存储工厂类"""

    _instance = None
    _store = None

    @classmethod
    def get_instance(cls) -> BaseVectorStore:
        """获取向量存储单例"""
        if cls._store is None:
            cls._store = cls.create_store(vector_db_config.db_type)
        return cls._store

    @classmethod
    def create_store(cls, store_type: str) -> BaseVectorStore:
        """创建向量存储实例

        Args:
            store_type: 存储类型，支持 'chroma' 或 'faiss'

        Returns:
            向量存储实例
        """
        store_type = store_type.lower()

        if store_type == "chroma":
            logger.info("创建 ChromaDB 向量存储")
            return ChromaVectorStore()
        elif store_type == "faiss":
            logger.info("创建 FAISS 向量存储")
            return FAISSVectorStore()
        else:
            raise ValueError(f"不支持的向量存储类型: {store_type}")

    @classmethod
    def reset(cls):
        """重置单例实例"""
        cls._store = None
