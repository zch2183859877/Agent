"""加载器测试"""

import pytest
from pathlib import Path
from unittest.mock import Mock, AsyncMock, patch

from src.loaders.base import BaseLoader, LoadResult
from src.loaders.local_loader import LocalLoader
from src.loaders.code_loader import CodeLoader
from src.loaders.factory import LoaderFactory


@pytest.fixture
def sample_text_file(tmp_path):
    """创建示例文本文件"""
    file_path = tmp_path / "test.txt"
    file_path.write_text("这是一个测试文档的内容。\n包含多行文本。", encoding="utf-8")
    return file_path


@pytest.fixture
def sample_markdown_file(tmp_path):
    """创建示例 Markdown 文件"""
    file_path = tmp_path / "test.md"
    file_path.write_text("# 测试标题\n\n这是测试内容。\n\n## 章节1\n\n内容1", encoding="utf-8")
    return file_path


@pytest.fixture
def sample_python_file(tmp_path):
    """创建示例 Python 文件"""
    file_path = tmp_path / "test.py"
    file_path.write_text("def hello():\n    print('Hello, World!')\n", encoding="utf-8")
    return file_path


@pytest.mark.asyncio
async def test_local_loader_text(sample_text_file):
    """测试本地加载器加载文本文件"""
    loader = LocalLoader(base_path=str(sample_text_file.parent))
    results = await loader.load(directory=str(sample_text_file.parent))

    assert len(results) > 0
    assert any("测试文档" in r.content for r in results)


@pytest.mark.asyncio
async def test_local_loader_markdown(sample_markdown_file):
    """测试本地加载器加载 Markdown 文件"""
    loader = LocalLoader(base_path=str(sample_markdown_file.parent))
    results = await loader.load(directory=str(sample_markdown_file.parent))

    assert len(results) > 0
    assert any("测试标题" in r.content for r in results)


@pytest.mark.asyncio
async def test_code_loader(sample_python_file):
    """测试代码加载器"""
    loader = CodeLoader(repo_path=str(sample_python_file.parent))
    results = await loader.load(directory=str(sample_python_file.parent))

    assert len(results) > 0
    assert any("hello" in r.content for r in results)


@pytest.mark.asyncio
async def test_local_loader_single(sample_text_file):
    """测试本地加载器加载单个文件"""
    loader = LocalLoader(base_path=str(sample_text_file.parent))
    result = await loader.load_single(str(sample_text_file.name))

    assert result is not None
    assert "测试文档" in result.content


@pytest.mark.asyncio
async def test_load_result_creation():
    """测试加载结果创建"""
    result = LoadResult(
        content="测试内容",
        metadata={"title": "测试"},
        source="test",
        doc_id="test_1"
    )

    assert result.content == "测试内容"
    assert result.source == "test"
    assert result.doc_id == "test_1"


def test_loader_factory():
    """测试加载器工厂"""
    # 测试获取支持的类型
    supported_types = LoaderFactory.get_supported_types()
    assert "local" in supported_types
    assert "code" in supported_types


@pytest.mark.asyncio
async def test_code_loader_file_tree(sample_python_file):
    """测试代码加载器获取文件树"""
    loader = CodeLoader(repo_path=str(sample_python_file.parent))
    tree = await loader.get_file_tree()

    assert tree is not None
    assert "name" in tree
    assert "type" in tree


@pytest.mark.asyncio
async def test_code_loader_search(sample_python_file):
    """测试代码加载器搜索"""
    loader = CodeLoader(repo_path=str(sample_python_file.parent))
    results = await loader.search_code("hello")

    assert len(results) > 0
    assert any("hello" in str(r) for r in results)
