"""文档加载器模块"""

from .base import BaseLoader, LoadResult
from .confluence_loader import ConfluenceLoader
from .feishu_loader import FeishuLoader
from .local_loader import LocalLoader
from .code_loader import CodeLoader
from .factory import LoaderFactory

__all__ = [
    "BaseLoader",
    "LoadResult",
    "ConfluenceLoader",
    "FeishuLoader",
    "LocalLoader",
    "CodeLoader",
    "LoaderFactory",
]
