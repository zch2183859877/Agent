"""ChromaDB 向量存储实现"""

import uuid
from typing import List, Dict, Any, Optional
from pathlib import Path

import chromadb
from chromadb.config import Settings as ChromaSettings
from loguru import logger

from .base import BaseVectorStore, Document, SearchResult
from config.settings import vector_db_config, llm_config


class ChromaVectorStore(BaseVectorStore):
    """ChromaDB 向量存储实现"""

    def __init__(self):
        self.persist_dir = Path(vector_db_config.chroma_persist_dir)
        self.persist_dir.mkdir(parents=True, exist_ok=True)
        self.collection_name = vector_db_config.collection_name

        # 初始化 ChromaDB 客户端
        self.client = chromadb.PersistentClient(
            path=str(self.persist_dir),
            settings=ChromaSettings(
                anonymized_telemetry=False,
                allow_reset=True,
            )
        )

        # 获取或创建集合
        self.collection = self.client.get_or_create_collection(
            name=self.collection_name,
            metadata={"hnsw:space": "cosine"}
        )

        logger.info(f"ChromaDB 初始化完成，持久化目录: {self.persist_dir}")

    async def add_documents(self, documents: List[Document]) -> List[str]:
        """添加文档到 ChromaDB"""
        if not documents:
            return []

        doc_ids = []
        contents = []
        metadatas = []
        ids = []

        for doc in documents:
            doc_id = doc.doc_id or str(uuid.uuid4())
            doc_ids.append(doc_id)
            ids.append(doc_id)
            contents.append(doc.content)
            metadatas.append(doc.metadata)

        try:
            self.collection.add(
                ids=ids,
                documents=contents,
                metadatas=metadatas
            )
            logger.info(f"成功添加 {len(documents)} 个文档到 ChromaDB")
            return doc_ids
        except Exception as e:
            logger.error(f"添加文档到 ChromaDB 失败: {e}")
            raise

    async def search(
        self,
        query: str,
        top_k: int = 5,
        filter_metadata: Optional[Dict[str, Any]] = None
    ) -> List[SearchResult]:
        """在 ChromaDB 中进行相似性搜索"""
        try:
            where = filter_metadata if filter_metadata else None

            results = self.collection.query(
                query_texts=[query],
                n_results=top_k,
                where=where,
                include=["documents", "metadatas", "distances"]
            )

            search_results = []
            if results and results["ids"] and results["ids"][0]:
                for i, doc_id in enumerate(results["ids"][0]):
                    document = Document(
                        content=results["documents"][0][i],
                        metadata=results["metadatas"][0][i] if results["metadatas"] else {},
                        doc_id=doc_id
                    )
                    # ChromaDB 返回的是距离，转换为相似度分数
                    distance = results["distances"][0][i] if results["distances"] else 0
                    score = 1.0 - distance  # cosine 距离转换为相似度

                    search_results.append(SearchResult(
                        document=document,
                        score=score
                    ))

            logger.info(f"ChromaDB 搜索完成，查询: '{query[:50]}...', 返回 {len(search_results)} 条结果")
            return search_results

        except Exception as e:
            logger.error(f"ChromaDB 搜索失败: {e}")
            raise

    async def delete_documents(self, doc_ids: List[str]) -> bool:
        """从 ChromaDB 删除文档"""
        try:
            self.collection.delete(ids=doc_ids)
            logger.info(f"成功从 ChromaDB 删除 {len(doc_ids)} 个文档")
            return True
        except Exception as e:
            logger.error(f"从 ChromaDB 删除文档失败: {e}")
            return False

    async def update_document(self, doc_id: str, document: Document) -> bool:
        """更新 ChromaDB 中的文档"""
        try:
            self.collection.update(
                ids=[doc_id],
                documents=[document.content],
                metadatas=[document.metadata]
            )
            logger.info(f"成功更新 ChromaDB 文档: {doc_id}")
            return True
        except Exception as e:
            logger.error(f"更新 ChromaDB 文档失败: {e}")
            return False

    async def get_document(self, doc_id: str) -> Optional[Document]:
        """从 ChromaDB 获取文档"""
        try:
            result = self.collection.get(
                ids=[doc_id],
                include=["documents", "metadatas"]
            )

            if result and result["ids"]:
                return Document(
                    content=result["documents"][0],
                    metadata=result["metadatas"][0] if result["metadatas"] else {},
                    doc_id=doc_id
                )
            return None
        except Exception as e:
            logger.error(f"从 ChromaDB 获取文档失败: {e}")
            return None

    async def list_documents(
        self,
        filter_metadata: Optional[Dict[str, Any]] = None,
        limit: int = 100,
        offset: int = 0
    ) -> List[Document]:
        """列出 ChromaDB 中的文档"""
        try:
            where = filter_metadata if filter_metadata else None

            result = self.collection.get(
                where=where,
                limit=limit,
                offset=offset,
                include=["documents", "metadatas"]
            )

            documents = []
            if result and result["ids"]:
                for i, doc_id in enumerate(result["ids"]):
                    documents.append(Document(
                        content=result["documents"][i],
                        metadata=result["metadatas"][i] if result["metadatas"] else {},
                        doc_id=doc_id
                    ))

            return documents
        except Exception as e:
            logger.error(f"列出 ChromaDB 文档失败: {e}")
            return []

    async def count(self, filter_metadata: Optional[Dict[str, Any]] = None) -> int:
        """统计 ChromaDB 中的文档数量"""
        try:
            where = filter_metadata if filter_metadata else None
            return self.collection.count(where=where)
        except Exception as e:
            logger.error(f"统计 ChromaDB 文档数量失败: {e}")
            return 0

    async def clear(self) -> bool:
        """清空 ChromaDB 集合"""
        try:
            self.client.delete_collection(self.collection_name)
            self.collection = self.client.get_or_create_collection(
                name=self.collection_name,
                metadata={"hnsw:space": "cosine"}
            )
            logger.info("成功清空 ChromaDB 集合")
            return True
        except Exception as e:
            logger.error(f"清空 ChromaDB 集合失败: {e}")
            return False
