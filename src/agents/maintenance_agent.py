"""维护 Agent

负责定期检测文档过期内容，同步更新，并维护知识库的健康状态。
"""

from typing import List, Dict, Any, Optional
from datetime import datetime, timedelta
from dataclasses import dataclass

from anthropic import AsyncAnthropic
from loguru import logger

from .base import BaseAgent, AgentResponse
from src.vectorstore.base import BaseVectorStore
from src.loaders.factory import LoaderFactory
from config.settings import llm_config, maintenance_config


@dataclass
class StaleDocument:
    """过期文档"""
    doc_id: str
    title: str
    source: str
    last_updated: datetime
    staleness_days: int
    reason: str


@dataclass
class MaintenanceReport:
    """维护报告"""
    total_documents: int
    stale_documents: List[StaleDocument]
    updated_documents: List[str]
    failed_documents: List[str]
    recommendations: List[str]
    execution_time: float


class MaintenanceAgent(BaseAgent):
    """维护 Agent

    职责：
    1. 定期扫描知识库中的文档
    2. 检测过期或可能过时的内容
    3. 从源系统同步最新版本
    4. 生成维护报告
    5. 提供优化建议
    """

    def __init__(self, vector_store: BaseVectorStore):
        super().__init__("maintenance_agent")
        self.vector_store = vector_store
        self.client = AsyncAnthropic(api_key=llm_config.anthropic_api_key)
        self.model = llm_config.anthropic_model
        self.staleness_days = maintenance_config.staleness_days

        self.system_prompt = """你是一个知识库维护专家。你的任务是分析文档状态，识别可能过期或需要更新的内容，并提供维护建议。

请基于提供的文档信息，分析以下方面：
1. 文档的新鲜度（基于最后更新时间）
2. 内容的时效性（是否包含过时的信息）
3. 维护优先级建议

输出格式：
### 分析结果
[对文档状态的整体分析]

### 优先维护建议
[按优先级列出需要维护的文档和原因]

### 优化建议
[知识库整体优化建议]
"""

    async def execute(
        self,
        check_staleness: bool = True,
        sync_sources: bool = False,
        sources: Optional[List[str]] = None,
        **kwargs
    ) -> AgentResponse:
        """执行维护任务

        Args:
            check_staleness: 是否检查文档过期
            sync_sources: 是否同步源系统
            sources: 指定同步的数据源

        Returns:
            维护报告响应
        """
        start_time = datetime.now()

        try:
            self.logger.info("开始执行维护任务")

            stale_documents = []
            updated_documents = []
            failed_documents = []

            # 获取所有文档
            all_documents = await self.vector_store.list_documents(limit=1000)
            total_documents = await self.vector_store.count()

            # 检查文档过期
            if check_staleness:
                stale_documents = await self._check_staleness(all_documents)
                self.logger.info(f"发现 {len(stale_documents)} 个过期文档")

            # 同步源系统
            if sync_sources:
                sync_results = await self._sync_sources(sources)
                updated_documents = sync_results.get("updated", [])
                failed_documents = sync_results.get("failed", [])

            # 生成维护报告
            execution_time = (datetime.now() - start_time).total_seconds()
            report = MaintenanceReport(
                total_documents=total_documents,
                stale_documents=stale_documents,
                updated_documents=updated_documents,
                failed_documents=failed_documents,
                recommendations=await self._generate_recommendations(
                    total_documents, stale_documents
                ),
                execution_time=execution_time
            )

            # 格式化报告文本
            report_text = self._format_report(report)

            self.logger.info(f"维护任务完成，耗时: {execution_time:.2f}s")

            return self._create_success_response(
                content=report_text,
                metadata={
                    "maintenance_report": {
                        "total_documents": report.total_documents,
                        "stale_count": len(report.stale_documents),
                        "updated_count": len(report.updated_documents),
                        "failed_count": len(report.failed_documents),
                        "execution_time": report.execution_time
                    }
                }
            )

        except Exception as e:
            self.logger.error(f"维护任务失败: {e}")
            return self._create_error_response(str(e))

    async def _check_staleness(
        self,
        documents: List[Any]
    ) -> List[StaleDocument]:
        """检查文档过期状态"""
        stale_documents = []
        now = datetime.now()

        for doc in documents:
            try:
                # 获取文档更新时间
                updated_at_str = doc.metadata.get("updated_at") or doc.metadata.get("modified_at")

                if not updated_at_str:
                    continue

                # 解析时间
                try:
                    updated_at = datetime.fromisoformat(updated_at_str.replace('Z', '+00:00'))
                except ValueError:
                    continue

                # 计算过期天数
                staleness_days = (now - updated_at.replace(tzinfo=None)).days

                if staleness_days >= self.staleness_days:
                    stale_documents.append(StaleDocument(
                        doc_id=doc.doc_id or "",
                        title=doc.metadata.get("title", "无标题"),
                        source=doc.metadata.get("source", "未知"),
                        last_updated=updated_at,
                        staleness_days=staleness_days,
                        reason=f"文档已 {staleness_days} 天未更新"
                    ))

            except Exception as e:
                logger.warning(f"检查文档过期状态失败: {doc.doc_id}, 错误: {e}")

        return stale_documents

    async def _sync_sources(
        self,
        sources: Optional[List[str]] = None
    ) -> Dict[str, List[str]]:
        """同步数据源"""
        updated = []
        failed = []

        target_sources = sources or ["confluence", "feishu", "local"]

        for source in target_sources:
            try:
                loader = LoaderFactory.get_loader(source)
                # 加载最新文档
                results = await loader.load()

                for result in results:
                    try:
                        # 更新或添加到向量存储
                        from src.vectorstore.base import Document
                        doc = Document(
                            content=result.content,
                            metadata=result.metadata,
                            doc_id=result.doc_id
                        )

                        existing = await self.vector_store.get_document(result.doc_id)
                        if existing:
                            await self.vector_store.update_document(result.doc_id, doc)
                        else:
                            await self.vector_store.add_documents([doc])

                        updated.append(result.doc_id)
                    except Exception as e:
                        logger.warning(f"同步文档失败: {result.doc_id}, 错误: {e}")
                        failed.append(result.doc_id)

            except Exception as e:
                logger.error(f"同步数据源 {source} 失败: {e}")

        return {"updated": updated, "failed": failed}

    async def _generate_recommendations(
        self,
        total_documents: int,
        stale_documents: List[StaleDocument]
    ) -> List[str]:
        """生成优化建议"""
        recommendations = []

        # 基于规则的建议
        if len(stale_documents) > total_documents * 0.3:
            recommendations.append(
                "超过30%的文档已过期，建议立即进行大规模文档更新。"
            )

        if total_documents < 10:
            recommendations.append(
                "知识库文档数量较少，建议添加更多文档以提高覆盖率。"
            )

        # 按来源统计过期文档
        source_stale_count = {}
        for doc in stale_documents:
            source_stale_count[doc.source] = source_stale_count.get(doc.source, 0) + 1

        for source, count in source_stale_count.items():
            if count > 5:
                recommendations.append(
                    f"数据源 '{source}' 有 {count} 个过期文档，建议优先同步该数据源。"
                )

        # 使用 LLM 生成更智能的建议
        if stale_documents:
            try:
                llm_recommendations = await self._get_llm_recommendations(
                    total_documents, stale_documents
                )
                recommendations.extend(llm_recommendations)
            except Exception as e:
                logger.warning(f"获取 LLM 建议失败: {e}")

        return recommendations

    async def _get_llm_recommendations(
        self,
        total_documents: int,
        stale_documents: List[StaleDocument]
    ) -> List[str]:
        """使用 LLM 生成维护建议"""
        # 构建提示
        stale_info = "\n".join([
            f"- {doc.title} ({doc.source}): {doc.staleness_days}天未更新"
            for doc in stale_documents[:10]  # 只发送前10个
        ])

        prompt = f"""知识库状态：
- 总文档数: {total_documents}
- 过期文档数: {len(stale_documents)}

过期文档详情：
{stale_info}

请提供3-5条具体的维护建议，每条建议一行，以"-"开头。"""

        try:
            response = await self.client.messages.create(
                model=self.model,
                max_tokens=500,
                messages=[{"role": "user", "content": prompt}]
            )

            content = response.content[0].text
            recommendations = [
                line.lstrip("- ").strip()
                for line in content.split("\n")
                if line.strip().startswith("-")
            ]

            return recommendations[:5]
        except Exception as e:
            logger.error(f"LLM 生成建议失败: {e}")
            return []

    def _format_report(self, report: MaintenanceReport) -> str:
        """格式化维护报告"""
        lines = [
            "# 知识库维护报告",
            f"\n执行时间: {report.execution_time:.2f} 秒",
            f"总文档数: {report.total_documents}",
            f"过期文档数: {len(report.stale_documents)}",
            f"已更新文档数: {len(report.updated_documents)}",
            f"更新失败文档数: {len(report.failed_documents)}",
            ""
        ]

        # 过期文档详情
        if report.stale_documents:
            lines.append("## 过期文档")
            for doc in report.stale_documents[:10]:
                lines.append(
                    f"- [{doc.source}] {doc.title}: {doc.reason}"
                )
            if len(report.stale_documents) > 10:
                lines.append(f"- ... 还有 {len(report.stale_documents) - 10} 个过期文档")
            lines.append("")

        # 维护建议
        if report.recommendations:
            lines.append("## 维护建议")
            for i, rec in enumerate(report.recommendations, 1):
                lines.append(f"{i}. {rec}")
            lines.append("")

        return "\n".join(lines)

    async def schedule_maintenance(
        self,
        check_interval_hours: int = 24
    ):
        """调度定期维护任务（需要配合外部调度器使用）"""
        self.logger.info(f"维护任务已调度，检查间隔: {check_interval_hours} 小时")
        # 实际实现中，这里会返回调度配置
        # 由外部调度器（如 APScheduler 或 Celery）执行
        return {
            "interval_hours": check_interval_hours,
            "next_run": datetime.now() + timedelta(hours=check_interval_hours)
        }
