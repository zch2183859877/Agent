"""文档加载器基类"""

from abc import ABC, abstractmethod
from typing import List, Dict, Any, Optional
from dataclasses import dataclass, field
from datetime import datetime


@dataclass
class LoadResult:
    """加载结果"""
    content: str
    metadata: Dict[str, Any]
    source: str  # 来源标识
    doc_id: Optional[str] = None
    load_time: datetime = field(default_factory=datetime.now)


class BaseLoader(ABC):
    """文档加载器基类"""

    def __init__(self, source_name: str):
        self.source_name = source_name

    @abstractmethod
    async def load(self, **kwargs) -> List[LoadResult]:
        """加载文档

        Returns:
            加载结果列表
        """
        pass

    @abstractmethod
    async def load_single(self, doc_id: str) -> Optional[LoadResult]:
        """加载单个文档

        Args:
            doc_id: 文档 ID

        Returns:
            加载结果，不存在返回 None
        """
        pass

    def _create_metadata(
        self,
        title: str,
        doc_id: str,
        **extra
    ) -> Dict[str, Any]:
        """创建文档元数据"""
        metadata = {
            "source": self.source_name,
            "title": title,
            "doc_id": doc_id,
            "loaded_at": datetime.now().isoformat(),
        }
        metadata.update(extra)
        return metadata

    def _split_text(
        self,
        text: str,
        chunk_size: int = 1000,
        chunk_overlap: int = 200
    ) -> List[str]:
        """将文本分割为块

        Args:
            text: 原始文本
            chunk_size: 块大小
            chunk_overlap: 重叠大小

        Returns:
            文本块列表
        """
        if len(text) <= chunk_size:
            return [text]

        chunks = []
        start = 0
        while start < len(text):
            end = start + chunk_size

            # 尝试在句子边界分割
            if end < len(text):
                # 查找最近的句号、换行符
                for sep in ['\n\n', '\n', '。', '！', '？', '. ', '! ', '? ']:
                    last_sep = text.rfind(sep, start + chunk_size // 2, end)
                    if last_sep != -1:
                        end = last_sep + len(sep)
                        break

            chunk = text[start:end].strip()
            if chunk:
                chunks.append(chunk)

            start = end - chunk_overlap

        return chunks
