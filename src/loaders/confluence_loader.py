"""Confluence 文档加载器"""

from typing import List, Dict, Any, Optional
from datetime import datetime

import httpx
from bs4 import BeautifulSoup
from loguru import logger

from .base import BaseLoader, LoadResult
from config.settings import data_source_config


class ConfluenceLoader(BaseLoader):
    """Confluence 文档加载器"""

    def __init__(self):
        super().__init__("confluence")
        self.base_url = data_source_config.confluence_url.rstrip('/')
        self.username = data_source_config.confluence_username
        self.api_token = data_source_config.confluence_api_token
        self.client = httpx.AsyncClient(
            base_url=self.base_url,
            auth=(self.username, self.api_token),
            timeout=30.0
        )

    async def load(
        self,
        space_key: Optional[str] = None,
        limit: int = 100,
        start: int = 0
    ) -> List[LoadResult]:
        """加载 Confluence 文档

        Args:
            space_key: 空间键，为空则加载所有空间
            limit: 返回数量限制
            start: 起始位置

        Returns:
            加载结果列表
        """
        results = []

        try:
            # 获取页面列表
            params = {
                "limit": limit,
                "start": start,
                "expand": "body.storage,version,space"
            }

            if space_key:
                params["spaceKey"] = space_key

            response = await self.client.get(
                "/wiki/rest/api/content",
                params=params
            )
            response.raise_for_status()
            data = response.json()

            for page in data.get("results", []):
                try:
                    result = self._parse_page(page)
                    if result:
                        results.append(result)
                except Exception as e:
                    logger.warning(f"解析 Confluence 页面失败: {page.get('id')}, 错误: {e}")

            logger.info(f"从 Confluence 加载了 {len(results)} 个文档")
            return results

        except Exception as e:
            logger.error(f"从 Confluence 加载文档失败: {e}")
            raise

    async def load_single(self, doc_id: str) -> Optional[LoadResult]:
        """加载单个 Confluence 页面"""
        try:
            response = await self.client.get(
                f"/wiki/rest/api/content/{doc_id}",
                params={"expand": "body.storage,version,space"}
            )
            response.raise_for_status()
            page = response.json()
            return self._parse_page(page)
        except Exception as e:
            logger.error(f"从 Confluence 加载文档 {doc_id} 失败: {e}")
            return None

    def _parse_page(self, page: Dict[str, Any]) -> Optional[LoadResult]:
        """解析 Confluence 页面数据"""
        try:
            page_id = page.get("id", "")
            title = page.get("title", "无标题")
            body = page.get("body", {}).get("storage", {}).get("value", "")
            version = page.get("version", {})
            space = page.get("space", {})

            # 清理 HTML 内容
            content = self._clean_html(body)

            if not content.strip():
                return None

            metadata = self._create_metadata(
                title=title,
                doc_id=page_id,
                space_key=space.get("key", ""),
                space_name=space.get("name", ""),
                version=version.get("number", 1),
                created_at=page.get("history", {}).get("createdDate", ""),
                updated_at=version.get("when", ""),
                url=f"{self.base_url}/wiki{page.get('_links', {}).get('webui', '')}"
            )

            return LoadResult(
                content=content,
                metadata=metadata,
                source=self.source_name,
                doc_id=page_id
            )
        except Exception as e:
            logger.error(f"解析 Confluence 页面数据失败: {e}")
            return None

    def _clean_html(self, html: str) -> str:
        """清理 HTML 内容"""
        if not html:
            return ""

        soup = BeautifulSoup(html, "html.parser")

        # 移除脚本和样式
        for tag in soup(["script", "style"]):
            tag.decompose()

        # 提取文本
        text = soup.get_text(separator="\n", strip=True)

        # 清理多余空行
        lines = [line.strip() for line in text.split("\n")]
        lines = [line for line in lines if line]

        return "\n".join(lines)

    async def search_pages(
        self,
        query: str,
        space_key: Optional[str] = None,
        limit: int = 20
    ) -> List[Dict[str, Any]]:
        """搜索 Confluence 页面"""
        try:
            params = {
                "cql": f'text ~ "{query}"',
                "limit": limit,
                "expand": "version,space"
            }

            if space_key:
                params["cql"] += f' AND space = "{space_key}"'

            response = await self.client.get(
                "/wiki/rest/api/search",
                params=params
            )
            response.raise_for_status()
            data = response.json()

            return [
                {
                    "id": result.get("id"),
                    "title": result.get("title"),
                    "type": result.get("type"),
                    "url": f"{self.base_url}/wiki{result.get('_links', {}).get('webui', '')}"
                }
                for result in data.get("results", [])
            ]
        except Exception as e:
            logger.error(f"搜索 Confluence 页面失败: {e}")
            return []

    async def close(self):
        """关闭 HTTP 客户端"""
        await self.client.aclose()
