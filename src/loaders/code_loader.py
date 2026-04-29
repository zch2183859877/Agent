"""代码仓库加载器"""

import os
import subprocess
from typing import List, Dict, Any, Optional
from pathlib import Path
from datetime import datetime

from loguru import logger

from .base import BaseLoader, LoadResult


class CodeLoader(BaseLoader):
    """代码仓库加载器"""

    SUPPORTED_EXTENSIONS = {
        '.py', '.js', '.ts', '.jsx', '.tsx',
        '.java', '.go', '.rs', '.rb',
        '.c', '.cpp', '.h', '.hpp',
        '.cs', '.swift', '.kt',
        '.sh', '.bash',
        '.sql',
        '.yaml', '.yml', '.toml', '.ini', '.cfg',
        '.dockerfile', '.makefile',
    }

    IGNORE_DIRS = {
        '.git', '.svn', '.hg',
        'node_modules', '__pycache__', '.pytest_cache',
        'venv', 'env', '.env',
        'dist', 'build', 'target',
        '.idea', '.vscode',
        'vendor',
    }

    IGNORE_FILES = {
        '.gitignore', '.gitmodules',
        'package-lock.json', 'yarn.lock', 'pnpm-lock.yaml',
        'poetry.lock', 'Pipfile.lock',
        '.DS_Store', 'Thumbs.db',
    }

    def __init__(self, repo_path: str = "."):
        super().__init__("code")
        self.repo_path = Path(repo_path).resolve()

    async def load(
        self,
        directory: Optional[str] = None,
        file_pattern: str = "*",
        include_tests: bool = True,
        max_file_size: int = 100000  # 100KB
    ) -> List[LoadResult]:
        """加载代码文件

        Args:
            directory: 目录路径，为空则使用 repo_path
            file_pattern: 文件匹配模式
            include_tests: 是否包含测试文件
            max_file_size: 最大文件大小（字节）

        Returns:
            加载结果列表
        """
        results = []
        target_dir = Path(directory) if directory else self.repo_path

        if not target_dir.exists():
            logger.warning(f"目录不存在: {target_dir}")
            return results

        try:
            # 遍历目录
            for root, dirs, files in os.walk(target_dir):
                # 过滤忽略的目录
                dirs[:] = [d for d in dirs if d not in self.IGNORE_DIRS]

                for file_name in files:
                    file_path = Path(root) / file_name

                    # 检查文件扩展名
                    if file_path.suffix.lower() not in self.SUPPORTED_EXTENSIONS:
                        continue

                    # 检查忽略的文件
                    if file_name in self.IGNORE_FILES:
                        continue

                    # 检查文件大小
                    if file_path.stat().st_size > max_file_size:
                        continue

                    # 是否包含测试文件
                    if not include_tests and self._is_test_file(file_path):
                        continue

                    try:
                        result = await self._load_code_file(file_path, target_dir)
                        if result:
                            results.append(result)
                    except Exception as e:
                        logger.warning(f"加载代码文件失败: {file_path}, 错误: {e}")

            logger.info(f"从代码仓库加载了 {len(results)} 个文件")
            return results

        except Exception as e:
            logger.error(f"从代码仓库加载文件失败: {e}")
            raise

    async def load_single(self, doc_id: str) -> Optional[LoadResult]:
        """加载单个代码文件"""
        try:
            file_path = self.repo_path / doc_id

            if not file_path.exists():
                logger.warning(f"文件不存在: {doc_id}")
                return None

            return await self._load_code_file(file_path, self.repo_path)
        except Exception as e:
            logger.error(f"加载代码文件 {doc_id} 失败: {e}")
            return None

    async def _load_code_file(
        self,
        file_path: Path,
        base_dir: Path
    ) -> Optional[LoadResult]:
        """加载单个代码文件"""
        try:
            # 获取相对路径作为 doc_id
            relative_path = file_path.relative_to(base_dir)
            doc_id = str(relative_path).replace('\\', '/')

            # 读取文件内容
            content = self._read_file(file_path)
            if not content or not content.strip():
                return None

            # 获取文件信息
            stat = file_path.stat()
            language = self._detect_language(file_path)

            metadata = self._create_metadata(
                title=file_path.name,
                doc_id=doc_id,
                file_path=str(file_path),
                file_name=file_path.name,
                file_extension=file_path.suffix,
                language=language,
                file_size=stat.st_size,
                modified_at=datetime.fromtimestamp(stat.st_mtime).isoformat(),
                is_test=self._is_test_file(file_path)
            )

            return LoadResult(
                content=content,
                metadata=metadata,
                source=self.source_name,
                doc_id=doc_id
            )
        except Exception as e:
            logger.error(f"读取代码文件失败: {file_path}, 错误: {e}")
            return None

    def _read_file(self, file_path: Path) -> Optional[str]:
        """读取文件内容"""
        encodings = ['utf-8', 'latin-1']

        for encoding in encodings:
            try:
                return file_path.read_text(encoding=encoding)
            except UnicodeDecodeError:
                continue

        return None

    def _detect_language(self, file_path: Path) -> str:
        """检测编程语言"""
        ext_to_lang = {
            '.py': 'python',
            '.js': 'javascript',
            '.ts': 'typescript',
            '.jsx': 'react',
            '.tsx': 'react-typescript',
            '.java': 'java',
            '.go': 'go',
            '.rs': 'rust',
            '.rb': 'ruby',
            '.c': 'c',
            '.cpp': 'cpp',
            '.h': 'c-header',
            '.hpp': 'cpp-header',
            '.cs': 'csharp',
            '.swift': 'swift',
            '.kt': 'kotlin',
            '.sh': 'shell',
            '.bash': 'bash',
            '.sql': 'sql',
            '.yaml': 'yaml',
            '.yml': 'yaml',
            '.toml': 'toml',
            '.dockerfile': 'dockerfile',
        }
        return ext_to_lang.get(file_path.suffix.lower(), 'unknown')

    def _is_test_file(self, file_path: Path) -> bool:
        """判断是否为测试文件"""
        path_str = str(file_path).lower()
        test_indicators = ['test', 'spec', '_test', '.test', '_spec', '.spec']
        return any(indicator in path_str for indicator in test_indicators)

    async def get_file_tree(
        self,
        directory: Optional[str] = None,
        max_depth: int = 3
    ) -> Dict[str, Any]:
        """获取文件树结构"""
        target_dir = Path(directory) if directory else self.repo_path

        def build_tree(path: Path, depth: int) -> Dict[str, Any]:
            if depth > max_depth:
                return {"name": path.name, "type": "directory", "children": [{"name": "...", "type": "truncated"}]}

            tree = {
                "name": path.name,
                "type": "directory" if path.is_dir() else "file",
            }

            if path.is_dir():
                children = []
                try:
                    for item in sorted(path.iterdir()):
                        if item.name in self.IGNORE_DIRS:
                            continue
                        children.append(build_tree(item, depth + 1))
                except PermissionError:
                    pass
                tree["children"] = children
            else:
                tree["size"] = path.stat().st_size
                tree["language"] = self._detect_language(path)

            return tree

        return build_tree(target_dir, 0)

    async def search_code(
        self,
        query: str,
        directory: Optional[str] = None,
        file_pattern: str = "*"
    ) -> List[Dict[str, Any]]:
        """搜索代码内容"""
        results = []
        target_dir = Path(directory) if directory else self.repo_path

        for root, dirs, files in os.walk(target_dir):
            dirs[:] = [d for d in dirs if d not in self.IGNORE_DIRS]

            for file_name in files:
                file_path = Path(root) / file_name

                if file_path.suffix.lower() not in self.SUPPORTED_EXTENSIONS:
                    continue

                try:
                    content = self._read_file(file_path)
                    if content and query.lower() in content.lower():
                        # 找到匹配的行
                        lines = content.split('\n')
                        matching_lines = []
                        for i, line in enumerate(lines):
                            if query.lower() in line.lower():
                                matching_lines.append({
                                    "line_number": i + 1,
                                    "content": line.strip()
                                })

                        if matching_lines:
                            relative_path = file_path.relative_to(self.repo_path)
                            results.append({
                                "file": str(relative_path).replace('\\', '/'),
                                "matches": matching_lines[:5]  # 最多返回5个匹配
                            })
                except Exception:
                    continue

        return results
