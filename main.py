"""RAG Knowledge Agent 主程序入口"""

import asyncio
import sys
from pathlib import Path

import uvicorn
from loguru import logger

# 添加项目根目录到 Python 路径
sys.path.insert(0, str(Path(__file__).parent))

from src.utils.logger import setup_logger
from config.settings import app_config


def main():
    """主函数"""
    # 配置日志
    setup_logger()

    logger.info("=" * 50)
    logger.info("RAG Knowledge Agent 启动中...")
    logger.info("=" * 50)

    # 启动 FastAPI 服务
    uvicorn.run(
        "src.api:app",
        host=app_config.host,
        port=app_config.port,
        reload=app_config.debug,
        log_level=app_config.log_level.lower(),
        access_log=True
    )


if __name__ == "__main__":
    main()
