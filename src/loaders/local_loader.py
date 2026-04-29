"""本地文件加载器"""

import os
from typing import List, Dict, Any, Optional
from pathlib import Path
from datetime import datetime

from loguru import logger

from .base import BaseLoader, LoadResult


class LocalLoader(BaseLoader):
    """本地文件加载器"""

    SUPPORTED_EXTENSIONS = {
        '.txt', '.md', '.markdown',
        '.pdf', '.doc', '.docx',
        '.html', '.htm',
        '.json', '.csv',
    }

    def __init__(self, base_path: str = "./data"):
        super().__init__("local")
        self.base_path = Path(base_path)
        self.base_path.mkdir(parents=True, exist_ok=True)

    async def load(
        self,
        directory: Optional[str] = None,
        file_pattern: str = "*",
        recursive: bool = True
    ) -> List[LoadResult]:
        """加载本地文件

        Args:
            directory: 目录路径，为空则使用 base_path
            file_pattern: 文件匹配模式
            recursive: 是否递归搜索子目录

        Returns:
            加载结果列表
        """
        results = []
        target_dir = Path(directory) if directory else self.base_path

        if not target_dir.exists():
            logger.warning(f"目录不存在: {target_dir}")
            return results

        try:
            # 获取文件列表
            if recursive:
                pattern = f"**/{file_pattern}"
            else:
                pattern = file_pattern

            files = list(target_dir.glob(pattern))

            for file_path in files:
                if file_path.is_file() and file_path.suffix.lower() in self.SUPPORTED_EXTENSIONS:
                    try:
                        result = await self._load_file(file_path, target_dir)
                        if result:
                            results.append(result)
                    except Exception as e:
                        logger.warning(f"加载文件失败: {file_path}, 错误: {e}")

            logger.info(f"从本地加载了 {len(results)} 个文档")
            return results

        except Exception as e:
            logger.error(f"从本地加载文档失败: {e}")
            raise

    async def load_single(self, doc_id: str) -> Optional[LoadResult]:
        """加载单个本地文件"""
        try:
            file_path = Path(doc_id)
            if not file_path.exists():
                # 尝试在 base_path 下查找
                file_path = self.base_path / doc_id

            if not file_path.exists():
                logger.warning(f"文件不存在: {doc_id}")
                return None

            return await self._load_file(file_path, self.base_path)
        except Exception as e:
            logger.error(f"加载文件 {doc_id} 失败: {e}")
            return None

    async def _load_file(
        self,
        file_path: Path,
        base_dir: Path
    ) -> Optional[LoadResult]:
        """加载单个文件"""
        try:
            # 获取相对路径作为 doc_id
            relative_path = file_path.relative_to(base_dir)
            doc_id = str(relative_path).replace('\\', '/')

            # 根据文件类型加载内容
            suffix = file_path.suffix.lower()
            content = await self._read_file_content(file_path, suffix)

            if not content or not content.strip():
                return None

            # 获取文件信息
            stat = file_path.stat()

            metadata = self._create_metadata(
                title=file_path.stem,
                doc_id=doc_id,
                file_path=str(file_path),
                file_name=file_path.name,
                file_extension=suffix,
                file_size=stat.st_size,
                created_at=datetime.fromtimestamp(stat.st_ctime).isoformat(),
                modified_at=datetime.fromtimestamp(stat.st_mtime).isoformat()
            )

            return LoadResult(
                content=content,
                metadata=metadata,
                source=self.source_name,
                doc_id=doc_id
            )
        except Exception as e:
            logger.error(f"读取文件失败: {file_path}, 错误: {e}")
            return None

    async def _read_file_content(
        self,
        file_path: Path,
        suffix: str
    ) -> Optional[str]:
        """读取文件内容"""
        try:
            if suffix in ('.txt', '.md', '.markdown', '.json', '.csv'):
                return self._read_text_file(file_path)
            elif suffix in ('.html', '.htm'):
                return self._read_html_file(file_path)
            elif suffix == '.pdf':
                return self._read_pdf_file(file_path)
            elif suffix in ('.doc', '.docx'):
                return self._read_docx_file(file_path)
            else:
                logger.warning(f"不支持的文件类型: {suffix}")
                return None
        except Exception as e:
            logger.error(f"读取文件内容失败: {file_path}, 错误: {e}")
            return None

    def _read_text_file(self, file_path: Path) -> str:
        """读取文本文件"""
        encodings = ['utf-8', 'gbk', 'gb2312', 'latin-1']

        for encoding in encodings:
            try:
                return file_path.read_text(encoding=encoding)
            except UnicodeDecodeError:
                continue

        raise ValueError(f"无法解码文件: {file_path}")

    def _read_html_file(self, file_path: Path) -> str:
        """读取 HTML 文件"""
        from bs4 import BeautifulSoup

        content = self._read_text_file(file_path)
        soup = BeautifulSoup(content, "html.parser")

        # 移除脚本和样式
        for tag in soup(["script", "style"]):
            tag.decompose()

        return soup.get_text(separator="\n", strip=True)

    def _read_pdf_file(self, file_path: Path) -> Optional[str]:
        """读取 PDF 文件"""
        try:
            from pypdf import PdfReader

            reader = PdfReader(str(file_path))
            text_parts = []

            for page in reader.pages:
                text = page.extract_text()
                if text:
                    text_parts.append(text)

            return "\n\n".join(text_parts) if text_parts else None
        except ImportError:
            logger.warning("未安装 pypdf，无法读取 PDF 文件")
            return None
        except Exception as e:
            logger.error(f"读取 PDF 文件失败: {e}")
            return None

    def _read_docx_file(self, file_path: Path) -> Optional[str]:
        """读取 Word 文件"""
        try:
            from docx import Document

            doc = Document(str(file_path))
            paragraphs = [p.text for p in doc.paragraphs if p.text.strip()]

            return "\n\n".join(paragraphs) if paragraphs else None
        except ImportError:
            logger.warning("未安装 python-docx，无法读取 Word 文件")
            return None
        except Exception as e:
            logger.error(f"读取 Word 文件失败: {e}")
            return None

    async def watch_directory(
        self,
        directory: Optional[str] = None,
        callback=None
    ):
        """监控目录变化（简化版本）"""
        # 实际生产中可使用 watchdog 库实现
        logger.info(f"目录监控功能需要额外实现: {directory or self.base_path}")
