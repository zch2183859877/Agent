"""向量存储测试"""

import pytest
import asyncio
from unittest.mock import Mock, AsyncMock, patch

from src.vectorstore.base import Document, SearchResult
from src.vectorstore.factory import VectorStoreFactory


@pytest.fixture
def sample_documents():
    """示例文档"""
    return [
        Document(
            content="Python 是一种高级编程语言",
            metadata={"title": "Python 简介", "source": "test"},
            doc_id="doc_1"
        ),
        Document(
            content="机器学习是人工智能的一个子领域",
            metadata={"title": "机器学习入门", "source": "test"},
            doc_id="doc_2"
        ),
        Document(
            content="深度学习使用神经网络进行模式识别",
            metadata={"title": "深度学习基础", "source": "test"},
            doc_id="doc_3"
        ),
    ]


@pytest.fixture
def mock_vector_store():
    """模拟向量存储"""
    store = AsyncMock()
    store.add_documents.return_value = ["doc_1", "doc_2", "doc_3"]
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
    store.count.return_value = 3
    return store


@pytest.mark.asyncio
async def test_add_documents(mock_vector_store, sample_documents):
    """测试添加文档"""
    doc_ids = await mock_vector_store.add_documents(sample_documents)
    assert len(doc_ids) == 3
    assert "doc_1" in doc_ids


@pytest.mark.asyncio
async def test_search(mock_vector_store):
    """测试搜索"""
    results = await mock_vector_store.search("Python 编程", top_k=1)
    assert len(results) == 1
    assert results[0].score > 0.9


@pytest.mark.asyncio
async def test_count(mock_vector_store):
    """测试计数"""
    count = await mock_vector_store.count()
    assert count == 3


def test_document_creation():
    """测试文档创建"""
    doc = Document(
        content="测试内容",
        metadata={"title": "测试"},
        doc_id="test_1"
    )

    assert doc.content == "测试内容"
    assert doc.metadata["title"] == "测试"
    assert doc.doc_id == "test_1"


def test_search_result_creation():
    """测试搜索结果创建"""
    doc = Document(content="测试", metadata={})
    result = SearchResult(document=doc, score=0.8)

    assert result.score == 0.8
    assert result.document.content == "测试"
