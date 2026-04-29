"""快速入门示例

演示如何使用 RAG Knowledge Agent 进行问答。
"""

import asyncio
import httpx
import json


# API 基础 URL
BASE_URL = "http://localhost:8000"


async def ask_question(question: str, session_id: str = None):
    """发送问答请求"""
    async with httpx.AsyncClient() as client:
        response = await client.post(
            f"{BASE_URL}/ask",
            json={
                "question": question,
                "session_id": session_id,
                "top_k": 5,
                "use_expansion": False
            }
        )
        return response.json()


async def ingest_local_documents(directory: str):
    """导入本地文档"""
    async with httpx.AsyncClient() as client:
        response = await client.post(
            f"{BASE_URL}/ingest",
            json={
                "source_type": "local",
                "directory": directory,
                "recursive": True
            }
        )
        return response.json()


async def run_maintenance():
    """运行维护任务"""
    async with httpx.AsyncClient() as client:
        response = await client.post(
            f"{BASE_URL}/maintenance",
            json={
                "check_staleness": True,
                "sync_sources": False
            }
        )
        return response.json()


async def get_document_stats():
    """获取文档统计"""
    async with httpx.AsyncClient() as client:
        response = await client.get(f"{BASE_URL}/documents/stats")
        return response.json()


async def main():
    """主函数"""
    print("=" * 50)
    print("RAG Knowledge Agent 快速入门示例")
    print("=" * 50)

    # 1. 导入文档
    print("\n1. 导入本地文档...")
    result = await ingest_local_documents("./data/sample")
    print(f"导入结果: {json.dumps(result, indent=2, ensure_ascii=False)}")

    # 2. 查看文档统计
    print("\n2. 查看文档统计...")
    stats = await get_document_stats()
    print(f"文档统计: {json.dumps(stats, indent=2, ensure_ascii=False)}")

    # 3. 提问
    print("\n3. 提问...")
    questions = [
        "什么是 Python？",
        "机器学习有哪些类型？",
        "Python 有哪些应用场景？",
    ]

    session_id = None
    for question in questions:
        print(f"\n问题: {question}")
        result = await ask_question(question, session_id)

        if result.get("success"):
            print(f"回答: {result['answer'][:200]}...")
            print(f"置信度: {result.get('confidence', 'N/A')}")
            print(f"处理时间: {result.get('processing_time', 'N/A')}s")

            # 保存 session_id 用于多轮对话
            if not session_id:
                session_id = result.get("session_id")
        else:
            print(f"错误: {result.get('error')}")

    # 4. 运行维护任务
    print("\n4. 运行维护任务...")
    maintenance_result = await run_maintenance()
    print(f"维护结果: {json.dumps(maintenance_result, indent=2, ensure_ascii=False)}")

    print("\n" + "=" * 50)
    print("示例完成！")
    print("=" * 50)


if __name__ == "__main__":
    asyncio.run(main())
