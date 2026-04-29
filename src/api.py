"""FastAPI 接口"""

from typing import List, Dict, Any, Optional
from datetime import datetime

from fastapi import FastAPI, HTTPException, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from loguru import logger

from src.agents.coordinator import AgentCoordinator
from src.vectorstore.factory import VectorStoreFactory
from src.utils.validators import (
    validate_query,
    validate_session_id,
    validate_top_k,
    validate_source_type
)
from config.settings import app_config


# 创建 FastAPI 应用
app = FastAPI(
    title="RAG Knowledge Agent",
    description="智能知识库问答与文档维护系统",
    version="1.0.0"
)

# 添加 CORS 中间件
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 全局变量
coordinator: Optional[AgentCoordinator] = None


# 请求模型
class AskRequest(BaseModel):
    """问答请求"""
    question: str = Field(..., description="用户问题", min_length=1, max_length=1000)
    session_id: Optional[str] = Field(None, description="会话 ID")
    top_k: int = Field(5, description="检索文档数量", ge=1, le=20)
    filter_metadata: Optional[Dict[str, Any]] = Field(None, description="元数据过滤条件")
    use_expansion: bool = Field(False, description="是否使用查询扩展")


class IngestRequest(BaseModel):
    """文档导入请求"""
    source_type: str = Field(..., description="数据源类型: confluence, feishu, local, code")
    directory: Optional[str] = Field(None, description="目录路径（local/code 类型）")
    space_key: Optional[str] = Field(None, description="Confluence 空间键")
    folder_token: Optional[str] = Field(None, description="飞书文件夹令牌")
    recursive: bool = Field(True, description="是否递归搜索")


class MaintenanceRequest(BaseModel):
    """维护请求"""
    check_staleness: bool = Field(True, description="是否检查文档过期")
    sync_sources: bool = Field(False, description="是否同步源系统")
    sources: Optional[List[str]] = Field(None, description="指定同步的数据源")


# 响应模型
class AskResponse(BaseModel):
    """问答响应"""
    success: bool
    answer: str
    session_id: str
    reasoning_steps: Optional[List[Dict[str, Any]]] = None
    confidence: Optional[float] = None
    sources: Optional[List[str]] = None
    follow_up_questions: Optional[List[str]] = None
    processing_time: float
    token_usage: Optional[Dict[str, int]] = None


class IngestResponse(BaseModel):
    """导入响应"""
    success: bool
    total_loaded: int
    total_ingested: int
    source_type: str
    error: Optional[str] = None


class MaintenanceResponse(BaseModel):
    """维护响应"""
    success: bool
    report: str
    total_documents: int
    stale_count: int
    updated_count: int
    execution_time: float


class HealthResponse(BaseModel):
    """健康检查响应"""
    status: str
    version: str
    uptime: float
    total_documents: int


# 启动时间
start_time = datetime.now()


@app.on_event("startup")
async def startup_event():
    """应用启动事件"""
    global coordinator

    try:
        # 初始化向量存储
        vector_store = VectorStoreFactory.get_instance()

        # 初始化协调器
        coordinator = AgentCoordinator(vector_store)

        logger.info("应用启动完成")
    except Exception as e:
        logger.error(f"应用启动失败: {e}")
        raise


@app.on_event("shutdown")
async def shutdown_event():
    """应用关闭事件"""
    from src.loaders.factory import LoaderFactory
    await LoaderFactory.close_all()
    logger.info("应用关闭")


@app.get("/health", response_model=HealthResponse)
async def health_check():
    """健康检查"""
    global coordinator

    total_documents = 0
    if coordinator:
        try:
            total_documents = await coordinator.vector_store.count()
        except Exception:
            pass

    uptime = (datetime.now() - start_time).total_seconds()

    return HealthResponse(
        status="healthy",
        version="1.0.0",
        uptime=uptime,
        total_documents=total_documents
    )


@app.post("/ask", response_model=AskResponse)
async def ask_question(request: AskRequest):
    """处理问答请求"""
    global coordinator

    if not coordinator:
        raise HTTPException(status_code=503, detail="服务未就绪")

    # 验证输入
    valid, error = validate_query(request.question)
    if not valid:
        raise HTTPException(status_code=400, detail=error)

    valid, error = validate_session_id(request.session_id)
    if not valid:
        raise HTTPException(status_code=400, detail=error)

    valid, error = validate_top_k(request.top_k)
    if not valid:
        raise HTTPException(status_code=400, detail=error)

    try:
        # 调用协调器处理问题
        response = await coordinator.ask(
            question=request.question,
            session_id=request.session_id,
            top_k=request.top_k,
            filter_metadata=request.filter_metadata,
            use_expansion=request.use_expansion
        )

        if not response.success:
            raise HTTPException(status_code=500, detail=response.error)

        # 提取推理结果
        reasoning_result = response.metadata.get("reasoning_result", {})

        return AskResponse(
            success=True,
            answer=response.content,
            session_id=request.session_id or response.metadata.get("session_id", ""),
            reasoning_steps=reasoning_result.get("reasoning_steps"),
            confidence=reasoning_result.get("confidence"),
            sources=reasoning_result.get("sources"),
            follow_up_questions=reasoning_result.get("follow_up_questions"),
            processing_time=response.processing_time,
            token_usage=response.token_usage
        )

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"处理问答请求失败: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/ingest", response_model=IngestResponse)
async def ingest_documents(request: IngestRequest, background_tasks: BackgroundTasks):
    """导入文档"""
    global coordinator

    if not coordinator:
        raise HTTPException(status_code=503, detail="服务未就绪")

    # 验证输入
    valid, error = validate_source_type(request.source_type)
    if not valid:
        raise HTTPException(status_code=400, detail=error)

    try:
        # 构建参数
        kwargs = {}
        if request.directory:
            kwargs["directory"] = request.directory
        if request.space_key:
            kwargs["space_key"] = request.space_key
        if request.folder_token:
            kwargs["folder_token"] = request.folder_token
        kwargs["recursive"] = request.recursive

        # 执行导入
        result = await coordinator.ingest_documents(
            source_type=request.source_type,
            **kwargs
        )

        return IngestResponse(
            success=result.get("success", False),
            total_loaded=result.get("total_loaded", 0),
            total_ingested=result.get("total_ingested", 0),
            source_type=request.source_type,
            error=result.get("error")
        )

    except Exception as e:
        logger.error(f"导入文档失败: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/maintenance", response_model=MaintenanceResponse)
async def run_maintenance(request: MaintenanceRequest):
    """运行维护任务"""
    global coordinator

    if not coordinator:
        raise HTTPException(status_code=503, detail="服务未就绪")

    try:
        response = await coordinator.run_maintenance(
            check_staleness=request.check_staleness,
            sync_sources=request.sync_sources,
            sources=request.sources
        )

        if not response.success:
            raise HTTPException(status_code=500, detail=response.error)

        report_metadata = response.metadata.get("maintenance_report", {})

        return MaintenanceResponse(
            success=True,
            report=response.content,
            total_documents=report_metadata.get("total_documents", 0),
            stale_count=report_metadata.get("stale_count", 0),
            updated_count=report_metadata.get("updated_count", 0),
            execution_time=report_metadata.get("execution_time", 0)
        )

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"运行维护任务失败: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/sessions/{session_id}/history")
async def get_session_history(session_id: str):
    """获取会话历史"""
    global coordinator

    if not coordinator:
        raise HTTPException(status_code=503, detail="服务未就绪")

    try:
        history = await coordinator.get_session_history(session_id)
        return {"session_id": session_id, "history": history}
    except Exception as e:
        logger.error(f"获取会话历史失败: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.delete("/sessions/{session_id}")
async def clear_session(session_id: str):
    """清除会话"""
    global coordinator

    if not coordinator:
        raise HTTPException(status_code=503, detail="服务未就绪")

    try:
        success = await coordinator.clear_session(session_id)
        if success:
            return {"message": f"会话 {session_id} 已清除"}
        else:
            raise HTTPException(status_code=404, detail="会话不存在")
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"清除会话失败: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/documents/stats")
async def get_document_stats():
    """获取文档统计"""
    global coordinator

    if not coordinator:
        raise HTTPException(status_code=503, detail="服务未就绪")

    try:
        total = await coordinator.vector_store.count()
        return {"total_documents": total}
    except Exception as e:
        logger.error(f"获取文档统计失败: {e}")
        raise HTTPException(status_code=500, detail=str(e))
