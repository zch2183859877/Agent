"""FAISS 向量存储实现"""

import json
import uuid
from typing import List, Dict, Any, Optional
from pathlib import Path
import numpy as np

import faiss
from loguru import logger
from openai import OpenAI

from .base import BaseVectorStore, Document, SearchResult
from config.settings import vector_db_config, llm_config


class FAISSVectorStore(BaseVectorStore):
    """FAISS 向量存储实现"""

    def __init__(self):
        self.index_path = Path(vector_db_config.faiss_index_path)
        self.index_path.mkdir(parents=True, exist_ok=True)
        self.dimension = vector_db_config.embedding_dimension

        # 初始化 OpenAI 客户端用于嵌入
        self.openai_client = OpenAI(api_key=llm_config.openai_api_key)
        self.embedding_model = llm_config.openai_embedding_model

        # 文档元数据存储
        self.metadata_file = self.index_path / "metadata.json"
        self.index_file = self.index_path / "index.faiss"

        # 加载或创建索引
        self._load_or_create_index()

        logger.info(f"FAISS 初始化完成，索引路径: {self.index_path}")

    def _load_or_create_index(self):
        """加载或创建 FAISS 索引"""
        if self.index_file.exists() and self.metadata_file.exists():
            try:
                self.index = faiss.read_index(str(self.index_file))
                with open(self.metadata_file, 'r', encoding='utf-8') as f:
                    self.documents_store = json.load(f)
                logger.info(f"加载现有 FAISS 索引，包含 {self.index.ntotal} 个文档")
            except Exception as e:
                logger.warning(f"加载 FAISS 索引失败，创建新索引: {e}")
                self._create_new_index()
        else:
            self._create_new_index()

    def _create_new_index(self):
        """创建新的 FAISS 索引"""
        self.index = faiss.IndexFlatIP(self.dimension)  # 使用内积相似度
        self.documents_store = {}
        logger.info("创建新的 FAISS 索引")

    def _save_index(self):
        """保存 FAISS 索引到磁盘"""
        try:
            faiss.write_index(self.index, str(self.index_file))
            with open(self.metadata_file, 'w', encoding='utf-8') as f:
                json.dump(self.documents_store, f, ensure_ascii=False, indent=2)
        except Exception as e:
            logger.error(f"保存 FAISS 索引失败: {e}")

    def _get_embedding(self, text: str) -> List[float]:
        """获取文本的嵌入向量"""
        try:
            response = self.openai_client.embeddings.create(
                model=self.embedding_model,
                input=text
            )
            return response.data[0].embedding
        except Exception as e:
            logger.error(f"获取嵌入向量失败: {e}")
            raise

    def _get_embeddings_batch(self, texts: List[str]) -> List[List[float]]:
        """批量获取文本的嵌入向量"""
        try:
            response = self.openai_client.embeddings.create(
                model=self.embedding_model,
                input=texts
            )
            return [item.embedding for item in response.data]
        except Exception as e:
            logger.error(f"批量获取嵌入向量失败: {e}")
            raise

    async def add_documents(self, documents: List[Document]) -> List[str]:
        """添加文档到 FAISS"""
        if not documents:
            return []

        doc_ids = []
        texts = [doc.content for doc in documents]

        try:
            # 批量获取嵌入向量
            embeddings = self._get_embeddings_batch(texts)
            embeddings_array = np.array(embeddings, dtype=np.float32)

            # 归一化向量以使用内积相似度
            faiss.normalize_L2(embeddings_array)

            # 添加到索引
            start_idx = self.index.ntotal
            self.index.add(embeddings_array)

            # 存储文档元数据
            for i, doc in enumerate(documents):
                doc_id = doc.doc_id or str(uuid.uuid4())
                doc_ids.append(doc_id)
                idx = start_idx + i
                self.documents_store[str(idx)] = {
                    "doc_id": doc_id,
                    "content": doc.content,
                    "metadata": doc.metadata
                }

            # 保存到磁盘
            self._save_index()

            logger.info(f"成功添加 {len(documents)} 个文档到 FAISS")
            return doc_ids

        except Exception as e:
            logger.error(f"添加文档到 FAISS 失败: {e}")
            raise

    async def search(
        self,
        query: str,
        top_k: int = 5,
        filter_metadata: Optional[Dict[str, Any]] = None
    ) -> List[SearchResult]:
        """在 FAISS 中进行相似性搜索"""
        try:
            # 获取查询的嵌入向量
            query_embedding = self._get_embedding(query)
            query_array = np.array([query_embedding], dtype=np.float32)
            faiss.normalize_L2(query_array)

            # 搜索
            k = min(top_k * 2, self.index.ntotal)  # 多搜索一些以便过滤
            scores, indices = self.index.search(query_array, k)

            search_results = []
            for score, idx in zip(scores[0], indices[0]):
                if idx == -1:  # FAISS 返回 -1 表示无效结果
                    continue

                doc_data = self.documents_store.get(str(idx))
                if not doc_data:
                    continue

                # 应用元数据过滤
                if filter_metadata:
                    match = all(
                        doc_data["metadata"].get(key) == value
                        for key, value in filter_metadata.items()
                    )
                    if not match:
                        continue

                document = Document(
                    content=doc_data["content"],
                    metadata=doc_data["metadata"],
                    doc_id=doc_data["doc_id"]
                )

                search_results.append(SearchResult(
                    document=document,
                    score=float(score)
                ))

                if len(search_results) >= top_k:
                    break

            logger.info(f"FAISS 搜索完成，查询: '{query[:50]}...', 返回 {len(search_results)} 条结果")
            return search_results

        except Exception as e:
            logger.error(f"FAISS 搜索失败: {e}")
            raise

    async def delete_documents(self, doc_ids: List[str]) -> bool:
        """从 FAISS 删除文档（重建索引）"""
        try:
            # 找到需要保留的文档索引
            ids_to_delete = set(doc_ids)
            indices_to_keep = []
            new_documents_store = {}

            for idx_str, doc_data in self.documents_store.items():
                if doc_data["doc_id"] not in ids_to_delete:
                    new_idx = len(indices_to_keep)
                    indices_to_keep.append(int(idx_str))
                    new_documents_store[str(new_idx)] = doc_data

            if not indices_to_keep:
                self._create_new_index()
                self._save_index()
                return True

            # 获取保留文档的向量
            vectors = np.vstack([
                self.index.reconstruct(idx)
                for idx in indices_to_keep
            ])

            # 重建索引
            self.index = faiss.IndexFlatIP(self.dimension)
            self.index.add(vectors)
            self.documents_store = new_documents_store

            self._save_index()

            logger.info(f"成功从 FAISS 删除 {len(doc_ids)} 个文档")
            return True

        except Exception as e:
            logger.error(f"从 FAISS 删除文档失败: {e}")
            return False

    async def update_document(self, doc_id: str, document: Document) -> bool:
        """更新 FAISS 中的文档"""
        try:
            # 找到文档对应的索引
            target_idx = None
            for idx_str, doc_data in self.documents_store.items():
                if doc_data["doc_id"] == doc_id:
                    target_idx = int(idx_str)
                    break

            if target_idx is None:
                logger.warning(f"文档 {doc_id} 不存在")
                return False

            # 获取新的嵌入向量
            embedding = self._get_embedding(document.content)
            embedding_array = np.array([embedding], dtype=np.float32)
            faiss.normalize_L2(embedding_array)

            # FAISS 不支持原地更新，需要重建索引
            vectors = []
            for i in range(self.index.ntotal):
                if i == target_idx:
                    vectors.append(embedding_array[0])
                else:
                    vectors.append(self.index.reconstruct(i))

            # 重建索引
            self.index = faiss.IndexFlatIP(self.dimension)
            self.index.add(np.vstack(vectors))

            # 更新元数据
            self.documents_store[str(target_idx)] = {
                "doc_id": doc_id,
                "content": document.content,
                "metadata": document.metadata
            }

            self._save_index()

            logger.info(f"成功更新 FAISS 文档: {doc_id}")
            return True

        except Exception as e:
            logger.error(f"更新 FAISS 文档失败: {e}")
            return False

    async def get_document(self, doc_id: str) -> Optional[Document]:
        """从 FAISS 获取文档"""
        try:
            for doc_data in self.documents_store.values():
                if doc_data["doc_id"] == doc_id:
                    return Document(
                        content=doc_data["content"],
                        metadata=doc_data["metadata"],
                        doc_id=doc_id
                    )
            return None
        except Exception as e:
            logger.error(f"从 FAISS 获取文档失败: {e}")
            return None

    async def list_documents(
        self,
        filter_metadata: Optional[Dict[str, Any]] = None,
        limit: int = 100,
        offset: int = 0
    ) -> List[Document]:
        """列出 FAISS 中的文档"""
        try:
            documents = []
            count = 0

            for doc_data in self.documents_store.values():
                # 应用元数据过滤
                if filter_metadata:
                    match = all(
                        doc_data["metadata"].get(key) == value
                        for key, value in filter_metadata.items()
                    )
                    if not match:
                        continue

                count += 1
                if count <= offset:
                    continue

                documents.append(Document(
                    content=doc_data["content"],
                    metadata=doc_data["metadata"],
                    doc_id=doc_data["doc_id"]
                ))

                if len(documents) >= limit:
                    break

            return documents
        except Exception as e:
            logger.error(f"列出 FAISS 文档失败: {e}")
            return []

    async def count(self, filter_metadata: Optional[Dict[str, Any]] = None) -> int:
        """统计 FAISS 中的文档数量"""
        if not filter_metadata:
            return len(self.documents_store)

        count = 0
        for doc_data in self.documents_store.values():
            match = all(
                doc_data["metadata"].get(key) == value
                for key, value in filter_metadata.items()
            )
            if match:
                count += 1
        return count

    async def clear(self) -> bool:
        """清空 FAISS 索引"""
        try:
            self._create_new_index()
            self._save_index()
            logger.info("成功清空 FAISS 索引")
            return True
        except Exception as e:
            logger.error(f"清空 FAISS 索引失败: {e}")
            return False
