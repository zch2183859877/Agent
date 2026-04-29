"""飞书文档加载器"""

from typing import List, Dict, Any, Optional
from datetime import datetime

import httpx
from loguru import logger

from .base import BaseLoader, LoadResult
from config.settings import data_source_config


class FeishuLoader(BaseLoader):
    """飞书文档加载器"""

    def __init__(self):
        super().__init__("feishu")
        self.app_id = data_source_config.feishu_app_id
        self.app_secret = data_source_config.feishu_app_secret
        self.base_url = "https://open.feishu.cn/open-apis"
        self.client = httpx.AsyncClient(timeout=30.0)
        self.tenant_access_token: Optional[str] = None

    async def _get_tenant_access_token(self) -> str:
        """获取租户访问令牌"""
        if self.tenant_access_token:
            return self.tenant_access_token

        try:
            response = await self.client.post(
                f"{self.base_url}/auth/v3/tenant_access_token/internal",
                json={
                    "app_id": self.app_id,
                    "app_secret": self.app_secret
                }
            )
            response.raise_for_status()
            data = response.json()
            self.tenant_access_token = data.get("tenant_access_token")
            return self.tenant_access_token
        except Exception as e:
            logger.error(f"获取飞书访问令牌失败: {e}")
            raise

    async def _request(
        self,
        method: str,
        path: str,
        **kwargs
    ) -> Dict[str, Any]:
        """发送飞书 API 请求"""
        token = await self._get_tenant_access_token()
        headers = {
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json"
        }

        response = await self.client.request(
            method,
            f"{self.base_url}{path}",
            headers=headers,
            **kwargs
        )
        response.raise_for_status()
        return response.json()

    async def load(
        self,
        folder_token: Optional[str] = None,
        limit: int = 100,
        page_token: Optional[str] = None
    ) -> List[LoadResult]:
        """加载飞书文档

        Args:
            folder_token: 文件夹令牌，为空则加载根目录
            limit: 返回数量限制
            page_token: 分页令牌

        Returns:
            加载结果列表
        """
        results = []

        try:
            # 获取文档列表
            params = {"folder_token": folder_token or ""}
            if page_token:
                params["page_token"] = page_token

            data = await self._request("GET", "/drive/v1/files", params=params)

            for item in data.get("data", {}).get("files", []):
                try:
                    if item.get("type") == "docx":
                        result = await self._load_docx(item.get("token"))
                        if result:
                            results.append(result)
                    elif item.get("type") == "doc":
                        result = await self._load_doc(item.get("token"))
                        if result:
                            results.append(result)
                except Exception as e:
                    logger.warning(f"加载飞书文档失败: {item.get('token')}, 错误: {e}")

                if len(results) >= limit:
                    break

            logger.info(f"从飞书加载了 {len(results)} 个文档")
            return results

        except Exception as e:
            logger.error(f"从飞书加载文档失败: {e}")
            raise

    async def load_single(self, doc_id: str) -> Optional[LoadResult]:
        """加载单个飞书文档"""
        try:
            # 尝试作为新版文档加载
            result = await self._load_docx(doc_id)
            if result:
                return result

            # 尝试作为旧版文档加载
            return await self._load_doc(doc_id)
        except Exception as e:
            logger.error(f"加载飞书文档 {doc_id} 失败: {e}")
            return None

    async def _load_docx(self, document_id: str) -> Optional[LoadResult]:
        """加载新版飞书文档 (docx)"""
        try:
            # 获取文档元信息
            meta_data = await self._request(
                "GET",
                f"/docx/v1/documents/{document_id}"
            )
            document = meta_data.get("data", {}).get("document", {})
            title = document.get("title", "无标题")

            # 获取文档内容
            content_data = await self._request(
                "GET",
                f"/docx/v1/documents/{document_id}/raw_content"
            )
            content = content_data.get("data", {}).get("content", "")

            if not content.strip():
                return None

            metadata = self._create_metadata(
                title=title,
                doc_id=document_id,
                doc_type="docx",
                revision_id=document.get("revision_id", ""),
                url=f"https://your-domain.feishu.cn/docx/{document_id}"
            )

            return LoadResult(
                content=content,
                metadata=metadata,
                source=self.source_name,
                doc_id=document_id
            )
        except Exception as e:
            logger.debug(f"加载飞书 docx 文档失败: {e}")
            return None

    async def _load_doc(self, document_id: str) -> Optional[LoadResult]:
        """加载旧版飞书文档 (doc)"""
        try:
            # 获取文档元信息
            meta_data = await self._request(
                "GET",
                f"/doc/v2/{document_id}"
            )
            document = meta_data.get("data", {}).get("document", {})
            title = document.get("title", "无标题")

            # 获取文档内容
            content_data = await self._request(
                "GET",
                f"/doc/v2/{document_id}/raw_content"
            )
            content = content_data.get("data", {}).get("content", "")

            if not content.strip():
                return None

            metadata = self._create_metadata(
                title=title,
                doc_id=document_id,
                doc_type="doc",
                url=f"https://your-domain.feishu.cn/doc/{document_id}"
            )

            return LoadResult(
                content=content,
                metadata=metadata,
                source=self.source_name,
                doc_id=document_id
            )
        except Exception as e:
            logger.debug(f"加载飞书 doc 文档失败: {e}")
            return None

    async def search_docs(
        self,
        query: str,
        count: int = 20
    ) -> List[Dict[str, Any]]:
        """搜索飞书文档"""
        try:
            data = await self._request(
                "POST",
                "/suite/docs-api/search/object",
                json={
                    "search_key": query,
                    "count": count,
                    "offset": 0,
                    "owner_ids": [],
                    "chat_ids": [],
                    "docs_types": ["docx", "doc"]
                }
            )

            return [
                {
                    "token": item.get("docs_token"),
                    "title": item.get("title"),
                    "type": item.get("docs_type"),
                    "url": item.get("url")
                }
                for item in data.get("data", {}).get("docs_entities", [])
            ]
        except Exception as e:
            logger.error(f"搜索飞书文档失败: {e}")
            return []

    async def close(self):
        """关闭 HTTP 客户端"""
        await self.client.aclose()
