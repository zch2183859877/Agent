"""检索 Agent

负责从多个数据源检索相关文档，进行初步筛选和排序。
"""

from typing import List, Dict, Any, Optional
from dataclasses import dataclass

from loguru import logger

from .base import BaseAgent, AgentResponse
from src.vectorstore.base import BaseVectorStore, SearchResult
from src.loaders.factory import LoaderFactory


@dataclass
class RetrievalResult:
    """检索结果"""
    documents: List[SearchResult]
    query: str
    sources: List[str]
    total_results: int


class RetrievalAgent(BaseAgent):
    """检索 Agent

    职责：
    1. 接收用户查询
    2. 从向量数据库进行相似性搜索
    3. 可选地从外部数据源实时检索
    4. 对结果进行去重和排序
    5. 返回最相关的文档列表
    """

    def __init__(self, vector_store: BaseVectorStore):
        super().__init__("retrieval_agent")
        self.vector_store = vector_store
        self.top_k = 5
        self.min_score = 0.3  # 最小相似度阈值

    async def execute(
        self,
        query: str,
        top_k: Optional[int] = None,
        filter_metadata: Optional[Dict[str, Any]] = None,
        sources: Optional[List[str]] = None,
        **kwargs
    ) -> AgentResponse:
        """执行检索任务

        Args:
            query: 用户查询
            top_k: 返回结果数量
            filter_metadata: 元数据过滤条件
            sources: 指定数据源列表

        Returns:
            检索结果响应
        """
        try:
            k = top_k or self.top_k
            self.logger.info(f"开始检索，查询: '{query[:50]}...', top_k: {k}")

            # 从向量数据库搜索
            search_results = await self.vector_store.search(
                query=query,
                top_k=k,
                filter_metadata=filter_metadata
            )

            # 过滤低分结果
            filtered_results = [
                result for result in search_results
                if result.score >= self.min_score
            ]

            self.logger.info(
                f"检索完成，找到 {len(search_results)} 个结果，"
                f"过滤后保留 {len(filtered_results)} 个"
            )

            # 构建响应
            retrieval_result = RetrievalResult(
                documents=filtered_results,
                query=query,
                sources=list(set(r.document.metadata.get("source", "unknown") for r in filtered_results)),
                total_results=len(filtered_results)
            )

            # 序列化结果
            result_data = self._serialize_results(retrieval_result)

            return self._create_success_response(
                content=self._format_results_text(retrieval_result),
                metadata={
                    "retrieval_result": result_data,
                    "query": query,
                    "total_results": retrieval_result.total_results,
                    "sources": retrieval_result.sources
                }
            )

        except Exception as e:
            self.logger.error(f"检索失败: {e}")
            return self._create_error_response(str(e))

    async def search_with_expansion(
        self,
        query: str,
        expanded_queries: List[str],
        top_k: int = 5
    ) -> AgentResponse:
        """使用查询扩展进行搜索

        Args:
            query: 原始查询
            expanded_queries: 扩展的查询列表
            top_k: 每个查询返回的结果数量

        Returns:
            合并后的检索结果
        """
        try:
            all_results = []
            seen_doc_ids = set()

            # 搜索原始查询
            original_results = await self.vector_store.search(query=query, top_k=top_k)
            for result in original_results:
                if result.document.doc_id not in seen_doc_ids:
                    all_results.append(result)
                    seen_doc_ids.add(result.document.doc_id)

            # 搜索扩展查询
            for expanded_query in expanded_queries:
                results = await self.vector_store.search(query=expanded_query, top_k=top_k)
                for result in results:
                    if result.document.doc_id not in seen_doc_ids:
                        all_results.append(result)
                        seen_doc_ids.add(result.document.doc_id)

            # 按分数排序
            all_results.sort(key=lambda x: x.score, reverse=True)

            # 取 top_k 个结果
            top_results = all_results[:top_k]

            retrieval_result = RetrievalResult(
                documents=top_results,
                query=query,
                sources=list(set(r.document.metadata.get("source", "unknown") for r in top_results)),
                total_results=len(top_results)
            )

            result_data = self._serialize_results(retrieval_result)

            return self._create_success_response(
                content=self._format_results_text(retrieval_result),
                metadata={
                    "retrieval_result": result_data,
                    "expanded_queries": expanded_queries,
                    "total_results": retrieval_result.total_results
                }
            )

        except Exception as e:
            self.logger.error(f"扩展搜索失败: {e}")
            return self._create_error_response(str(e))

    def _serialize_results(self, result: RetrievalResult) -> Dict[str, Any]:
        """序列化检索结果"""
        return {
            "query": result.query,
            "sources": result.sources,
            "total_results": result.total_results,
            "documents": [
                {
                    "doc_id": r.document.doc_id,
                    "content": r.document.content[:500],  # 截断过长内容
                    "metadata": r.document.metadata,
                    "score": r.score
                }
                for r in result.documents
            ]
        }

    def _format_results_text(self, result: RetrievalResult) -> str:
        """格式化检索结果为文本"""
        if not result.documents:
            return "未找到相关文档。"

        lines = [f"找到 {result.total_results} 个相关文档：\n"]

        for i, r in enumerate(result.documents, 1):
            doc = r.document
            title = doc.metadata.get("title", "无标题")
            source = doc.metadata.get("source", "未知来源")
            score = f"{r.score:.2f}"

            lines.append(f"{i}. [{source}] {title} (相似度: {score})")
            # 添加摘要
            content_preview = doc.content[:200].replace('\n', ' ')
            lines.append(f"   摘要: {content_preview}...")
            lines.append("")

        return "\n".join(lines)
