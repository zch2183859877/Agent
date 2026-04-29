"""Agent 测试"""

import pytest
from unittest.mock import Mock, AsyncMock, patch

from src.agents.base import AgentResponse, AgentStatus
from src.agents.retrieval_agent import RetrievalAgent
from src.agents.reasoning_agent import ReasoningAgent
from src.agents.maintenance_agent import MaintenanceAgent
from src.agents.coordinator import AgentCoordinator
from src.vectorstore.base import Document, SearchResult


@pytest.fixture
def mock_vector_store():
    """模拟向量存储"""
    store = AsyncMock()
    store.search.return_value = [
        SearchResult(
            document=Document(
                content="Python 是一种高级编程语言",
                metadata={"title": "Python 简介", "source": "test"},
                doc_id="doc_1"
            ),
            score=0.95
        )
    ]
    store.list_documents.return_value = [
        Document(
            content="测试内容",
            metadata={"title": "测试", "updated_at": "2024-01-01T00:00:00"},
            doc_id="doc_1"
        )
    ]
    store.count.return_value = 1
    store.get_document.return_value = None
    store.add_documents.return_value = ["doc_1"]
    store.update_document.return_value = True
    return store


@pytest.fixture
def mock_anthropic_response():
    """模拟 Anthropic 响应"""
    response = Mock()
    response.content = [Mock(text="### 最终回答\n\nPython 是一种高级编程语言。\n\n### 置信度\n90%\n\n### 后续问题\n- Python 有哪些应用场景？")]
    response.usage = Mock(input_tokens=100, output_tokens=200)
    return response


@pytest.mark.asyncio
async def test_retrieval_agent(mock_vector_store):
    """测试检索 Agent"""
    agent = RetrievalAgent(mock_vector_store)
    response = await agent.run(query="Python 编程")

    assert response.success is True
    assert "retrieval_result" in response.metadata
    assert response.processing_time > 0


@pytest.mark.asyncio
async def test_reasoning_agent(mock_anthropic_response):
    """测试推理 Agent"""
    with patch('anthropic.AsyncAnthropic') as mock_client:
        mock_client.return_value.messages.create = AsyncMock(return_value=mock_anthropic_response)

        agent = ReasoningAgent()
        response = await agent.run(
            question="什么是 Python？",
            context=[{"content": "Python 是一种编程语言", "metadata": {"title": "测试"}}]
        )

        assert response.success is True
        assert "reasoning_result" in response.metadata


@pytest.mark.asyncio
async def test_maintenance_agent(mock_vector_store):
    """测试维护 Agent"""
    with patch('anthropic.AsyncAnthropic') as mock_client:
        mock_client.return_value.messages.create = AsyncMock(
            return_value=Mock(content=[Mock(text="- 建议1\n- 建议2")])
        )

        agent = MaintenanceAgent(mock_vector_store)
        response = await agent.run(check_staleness=True)

        assert response.success is True
        assert "maintenance_report" in response.metadata


@pytest.mark.asyncio
async def test_coordinator(mock_vector_store, mock_anthropic_response):
    """测试协调器"""
    with patch('anthropic.AsyncAnthropic') as mock_client:
        mock_client.return_value.messages.create = AsyncMock(return_value=mock_anthropic_response)

        coordinator = AgentCoordinator(mock_vector_store)
        response = await coordinator.ask("什么是 Python？")

        assert response.success is True
        assert response.content is not None
        assert response.processing_time > 0


def test_agent_response_creation():
    """测试 Agent 响应创建"""
    response = AgentResponse(
        success=True,
        content="测试回答",
        metadata={"key": "value"},
        agent_name="test_agent",
        processing_time=1.5,
        token_usage={"total_tokens": 100}
    )

    assert response.success is True
    assert response.content == "测试回答"
    assert response.agent_name == "test_agent"
    assert response.processing_time == 1.5


def test_agent_status():
    """测试 Agent 状态"""
    assert AgentStatus.IDLE == "idle"
    assert AgentStatus.PROCESSING == "processing"
    assert AgentStatus.ERROR == "error"
    assert AgentStatus.COMPLETED == "completed"
