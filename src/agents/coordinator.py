"""Agent 协调器

负责协调多个 Agent 的协作，实现完整的问答流程。
"""

from typing import List, Dict, Any, Optional
from dataclasses import dataclass, field
from datetime import datetime

from loguru import logger

from .base import BaseAgent, AgentResponse
from .retrieval_agent import RetrievalAgent
from .reasoning_agent import ReasoningAgent
from .maintenance_agent import MaintenanceAgent
from src.vectorstore.base import BaseVectorStore


@dataclass
class ConversationTurn:
    """对话轮次"""
    role: str  # "user" 或 "assistant"
    content: str
    timestamp: datetime = field(default_factory=datetime.now)
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass
class ConversationContext:
    """对话上下文"""
    session_id: str
    history: List[ConversationTurn] = field(default_factory=list)
    metadata: Dict[str, Any] = field(default_factory=dict)

    def add_turn(self, role: str, content: str, metadata: Optional[Dict[str, Any]] = None):
        """添加对话轮次"""
        self.history.append(ConversationTurn(
            role=role,
            content=content,
            metadata=metadata or {}
        ))

    def get_recent_history(self, n: int = 5) -> List[Dict[str, str]]:
        """获取最近的对话历史"""
        return [
            {"role": turn.role, "content": turn.content}
            for turn in self.history[-n:]
        ]


class AgentCoordinator:
    """Agent 协调器

    职责：
    1. 管理对话上下文
    2. 协调检索 Agent 和推理 Agent 的协作
    3. 处理多轮对话
    4. 维护会话状态
    5. 提供统一的问答接口
    """

    def __init__(self, vector_store: BaseVectorStore):
        self.vector_store = vector_store

        # 初始化各个 Agent
        self.retrieval_agent = RetrievalAgent(vector_store)
        self.reasoning_agent = ReasoningAgent()
        self.maintenance_agent = MaintenanceAgent(vector_store)

        # 对话上下文管理
        self.conversations: Dict[str, ConversationContext] = {}

        logger.info("Agent 协调器初始化完成")

    async def ask(
        self,
        question: str,
        session_id: Optional[str] = None,
        top_k: int = 5,
        filter_metadata: Optional[Dict[str, Any]] = None,
        use_expansion: bool = False
    ) -> AgentResponse:
        """处理用户问题

        Args:
            question: 用户问题
            session_id: 会话 ID，为空则创建新会话
            top_k: 检索文档数量
            filter_metadata: 元数据过滤条件
            use_expansion: 是否使用查询扩展

        Returns:
            回答响应
        """
        start_time = datetime.now()

        try:
            # 获取或创建会话上下文
            session_id = session_id or self._generate_session_id()
            context = self._get_or_create_context(session_id)

            logger.info(f"处理问题，会话: {session_id}, 问题: '{question[:50]}...'")

            # 添加用户消息到历史
            context.add_turn("user", question)

            # 步骤1: 检索相关文档
            retrieval_response = await self._retrieve_documents(
                question, top_k, filter_metadata, use_expansion
            )

            if not retrieval_response.success:
                return retrieval_response

            # 提取检索结果
            retrieval_metadata = retrieval_response.metadata
            documents = retrieval_metadata.get("retrieval_result", {}).get("documents", [])

            # 步骤2: 进行推理
            reasoning_response = await self._reason(
                question, documents, context.get_recent_history()
            )

            if not reasoning_response.success:
                return reasoning_response

            # 添加助手回复到历史
            context.add_turn("assistant", reasoning_response.content, reasoning_response.metadata)

            # 计算总处理时间
            total_time = (datetime.now() - start_time).total_seconds()

            # 合并响应
            final_response = self._merge_responses(
                reasoning_response, retrieval_response, total_time
            )

            logger.info(f"问题处理完成，总耗时: {total_time:.2f}s")

            return final_response

        except Exception as e:
            logger.error(f"处理问题失败: {e}")
            return AgentResponse(
                success=False,
                content="",
                error=str(e)
            )

    async def _retrieve_documents(
        self,
        question: str,
        top_k: int,
        filter_metadata: Optional[Dict[str, Any]],
        use_expansion: bool
    ) -> AgentResponse:
        """检索相关文档"""
        if use_expansion:
            # 生成扩展查询
            expanded_queries = await self._expand_query(question)
            return await self.retrieval_agent.search_with_expansion(
                question, expanded_queries, top_k
            )
        else:
            return await self.retrieval_agent.run(
                query=question,
                top_k=top_k,
                filter_metadata=filter_metadata
            )

    async def _reason(
        self,
        question: str,
        documents: List[Dict[str, Any]],
        chat_history: List[Dict[str, str]]
    ) -> AgentResponse:
        """进行推理"""
        return await self.reasoning_agent.run(
            question=question,
            context=documents,
            chat_history=chat_history
        )

    async def _expand_query(self, query: str) -> List[str]:
        """扩展查询"""
        try:
            from anthropic import AsyncAnthropic
            from config.settings import llm_config

            client = AsyncAnthropic(api_key=llm_config.anthropic_api_key)

            prompt = f"""请将以下查询扩展为3-5个相关的查询，用于提高文档检索的召回率。

原始查询: {query}

要求：
1. 保持原始查询的核心意图
2. 使用不同的表述方式
3. 包含相关的同义词或近义词
4. 每个查询一行，以"-"开头

扩展查询："""

            response = await client.messages.create(
                model=llm_config.anthropic_model,
                max_tokens=300,
                messages=[{"role": "user", "content": prompt}]
            )

            content = response.content[0].text
            queries = [
                line.lstrip("- ").strip()
                for line in content.split("\n")
                if line.strip().startswith("-")
            ]

            return queries[:5]

        except Exception as e:
            logger.warning(f"查询扩展失败: {e}")
            return []

    def _merge_responses(
        self,
        reasoning_response: AgentResponse,
        retrieval_response: AgentResponse,
        total_time: float
    ) -> AgentResponse:
        """合并多个 Agent 的响应"""
        # 合并元数据
        merged_metadata = {
            **reasoning_response.metadata,
            "retrieval_metadata": retrieval_response.metadata,
            "total_processing_time": total_time
        }

        # 合并 token 使用量
        merged_token_usage = {
            "reasoning_tokens": reasoning_response.token_usage.get("total_tokens", 0),
            "total_tokens": (
                reasoning_response.token_usage.get("total_tokens", 0) +
                retrieval_response.token_usage.get("total_tokens", 0)
            )
        }

        return AgentResponse(
            success=True,
            content=reasoning_response.content,
            metadata=merged_metadata,
            agent_name="coordinator",
            processing_time=total_time,
            token_usage=merged_token_usage
        )

    def _get_or_create_context(self, session_id: str) -> ConversationContext:
        """获取或创建对话上下文"""
        if session_id not in self.conversations:
            self.conversations[session_id] = ConversationContext(
                session_id=session_id
            )
        return self.conversations[session_id]

    def _generate_session_id(self) -> str:
        """生成会话 ID"""
        import uuid
        return str(uuid.uuid4())

    async def clear_session(self, session_id: str) -> bool:
        """清除会话上下文"""
        if session_id in self.conversations:
            del self.conversations[session_id]
            logger.info(f"清除会话上下文: {session_id}")
            return True
        return False

    async def get_session_history(
        self,
        session_id: str
    ) -> List[Dict[str, Any]]:
        """获取会话历史"""
        context = self.conversations.get(session_id)
        if not context:
            return []

        return [
            {
                "role": turn.role,
                "content": turn.content,
                "timestamp": turn.timestamp.isoformat(),
                "metadata": turn.metadata
            }
            for turn in context.history
        ]

    async def run_maintenance(
        self,
        check_staleness: bool = True,
        sync_sources: bool = False,
        sources: Optional[List[str]] = None
    ) -> AgentResponse:
        """运行维护任务"""
        return await self.maintenance_agent.run(
            check_staleness=check_staleness,
            sync_sources=sync_sources,
            sources=sources
        )

    async def ingest_documents(
        self,
        source_type: str,
        **kwargs
    ) -> Dict[str, Any]:
        """导入文档到知识库

        Args:
            source_type: 数据源类型
            **kwargs: 数据源参数

        Returns:
            导入结果
        """
        try:
            from src.loaders.factory import LoaderFactory
            from src.vectorstore.base import Document

            # 获取加载器
            loader = LoaderFactory.get_loader(source_type)

            # 加载文档
            results = await loader.load(**kwargs)

            # 转换为向量存储格式
            documents = []
            for result in results:
                doc = Document(
                    content=result.content,
                    metadata=result.metadata,
                    doc_id=result.doc_id
                )
                documents.append(doc)

            # 批量添加到向量存储
            if documents:
                doc_ids = await self.vector_store.add_documents(documents)
                logger.info(f"成功导入 {len(doc_ids)} 个文档")

                return {
                    "success": True,
                    "total_loaded": len(results),
                    "total_ingested": len(doc_ids),
                    "source_type": source_type
                }
            else:
                return {
                    "success": True,
                    "total_loaded": 0,
                    "total_ingested": 0,
                    "source_type": source_type
                }

        except Exception as e:
            logger.error(f"导入文档失败: {e}")
            return {
                "success": False,
                "error": str(e),
                "source_type": source_type
            }
