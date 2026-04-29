"""Agent 基类"""

from abc import ABC, abstractmethod
from typing import List, Dict, Any, Optional
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum

from loguru import logger


class AgentStatus(str, Enum):
    """Agent 状态"""
    IDLE = "idle"
    PROCESSING = "processing"
    ERROR = "error"
    COMPLETED = "completed"


@dataclass
class AgentResponse:
    """Agent 响应"""
    success: bool
    content: str
    metadata: Dict[str, Any] = field(default_factory=dict)
    agent_name: str = ""
    processing_time: float = 0.0
    token_usage: Dict[str, int] = field(default_factory=dict)
    error: Optional[str] = None


class BaseAgent(ABC):
    """Agent 基类"""

    def __init__(self, name: str):
        self.name = name
        self.status = AgentStatus.IDLE
        self.logger = logger.bind(agent=name)

    @abstractmethod
    async def execute(self, **kwargs) -> AgentResponse:
        """执行 Agent 任务

        Returns:
            Agent 响应
        """
        pass

    async def run(self, **kwargs) -> AgentResponse:
        """运行 Agent（带状态管理）"""
        start_time = datetime.now()
        self.status = AgentStatus.PROCESSING

        try:
            self.logger.info(f"Agent {self.name} 开始执行")
            response = await self.execute(**kwargs)

            # 计算处理时间
            processing_time = (datetime.now() - start_time).total_seconds()
            response.processing_time = processing_time
            response.agent_name = self.name

            self.status = AgentStatus.COMPLETED
            self.logger.info(f"Agent {self.name} 执行完成，耗时: {processing_time:.2f}s")

            return response

        except Exception as e:
            self.status = AgentStatus.ERROR
            processing_time = (datetime.now() - start_time).total_seconds()

            self.logger.error(f"Agent {self.name} 执行失败: {e}")

            return AgentResponse(
                success=False,
                content="",
                agent_name=self.name,
                processing_time=processing_time,
                error=str(e)
            )

    def _create_success_response(
        self,
        content: str,
        metadata: Optional[Dict[str, Any]] = None,
        token_usage: Optional[Dict[str, int]] = None
    ) -> AgentResponse:
        """创建成功响应"""
        return AgentResponse(
            success=True,
            content=content,
            metadata=metadata or {},
            token_usage=token_usage or {}
        )

    def _create_error_response(
        self,
        error: str,
        metadata: Optional[Dict[str, Any]] = None
    ) -> AgentResponse:
        """创建错误响应"""
        return AgentResponse(
            success=False,
            content="",
            error=error,
            metadata=metadata or {}
        )

    def reset_status(self):
        """重置状态"""
        self.status = AgentStatus.IDLE
