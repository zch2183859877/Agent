"""应用配置模块"""

import os
from pathlib import Path
from typing import Optional
from pydantic import Field
from pydantic_settings import BaseSettings
from dotenv import load_dotenv

# 加载环境变量
load_dotenv()

# 项目根目录
BASE_DIR = Path(__file__).parent.parent


class LLMConfig(BaseSettings):
    """LLM 配置"""
    anthropic_api_key: str = Field(default="", alias="ANTHROPIC_API_KEY")
    anthropic_model: str = Field(default="claude-sonnet-4-20250514", alias="ANTHROPIC_MODEL")
    openai_api_key: str = Field(default="", alias="OPENAI_API_KEY")
    openai_embedding_model: str = Field(default="text-embedding-3-small", alias="OPENAI_EMBEDDING_MODEL")
    max_tokens: int = Field(default=4096, alias="MAX_TOKENS_PER_REQUEST")
    max_context_tokens: int = Field(default=8000, alias="MAX_CONTEXT_TOKENS")

    model_config = {"env_file": ".env", "extra": "ignore"}


class VectorDBConfig(BaseSettings):
    """向量数据库配置"""
    db_type: str = Field(default="chroma", alias="VECTOR_DB_TYPE")
    chroma_persist_dir: str = Field(default="./data/chroma_db", alias="CHROMA_PERSIST_DIR")
    faiss_index_path: str = Field(default="./data/faiss_index", alias="FAISS_INDEX_PATH")
    collection_name: str = "knowledge_base"
    embedding_dimension: int = 1536

    model_config = {"env_file": ".env", "extra": "ignore"}


class DataSourceConfig(BaseSettings):
    """数据源配置"""
    confluence_url: str = Field(default="", alias="CONFLUENCE_URL")
    confluence_username: str = Field(default="", alias="CONFLUENCE_USERNAME")
    confluence_api_token: str = Field(default="", alias="CONFLUENCE_API_TOKEN")
    feishu_app_id: str = Field(default="", alias="FEISHU_APP_ID")
    feishu_app_secret: str = Field(default="", alias="FEISHU_APP_SECRET")

    model_config = {"env_file": ".env", "extra": "ignore"}


class MaintenanceConfig(BaseSettings):
    """维护任务配置"""
    cron_hour: int = Field(default=2, alias="MAINTENANCE_CRON_HOUR")
    cron_minute: int = Field(default=0, alias="MAINTENANCE_CRON_MINUTE")
    staleness_days: int = Field(default=30, alias="DOC_STALENESS_DAYS")

    model_config = {"env_file": ".env", "extra": "ignore"}


class AppConfig(BaseSettings):
    """应用主配置"""
    host: str = Field(default="0.0.0.0", alias="API_HOST")
    port: int = Field(default=8000, alias="API_PORT")
    log_level: str = Field(default="INFO", alias="LOG_LEVEL")
    debug: bool = False

    model_config = {"env_file": ".env", "extra": "ignore"}


# 全局配置实例
llm_config = LLMConfig()
vector_db_config = VectorDBConfig()
data_source_config = DataSourceConfig()
maintenance_config = MaintenanceConfig()
app_config = AppConfig()
