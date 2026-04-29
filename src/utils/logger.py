"""日志配置模块"""

import sys
from pathlib import Path
from loguru import logger
from config.settings import app_config


def setup_logger():
    """配置日志系统"""
    # 移除默认处理器
    logger.remove()

    # 日志目录
    log_dir = Path("logs")
    log_dir.mkdir(exist_ok=True)

    # 控制台输出格式
    console_format = (
        "<green>{time:YYYY-MM-DD HH:mm:ss}</green> | "
        "<level>{level: <8}</level> | "
        "<cyan>{name}</cyan>:<cyan>{function}</cyan>:<cyan>{line}</cyan> | "
        "<level>{message}</level>"
    )

    # 文件输出格式
    file_format = (
        "{time:YYYY-MM-DD HH:mm:ss.SSS} | "
        "{level: <8} | "
        "{name}:{function}:{line} | "
        "{message}"
    )

    # 添加控制台处理器
    logger.add(
        sys.stdout,
        format=console_format,
        level=app_config.log_level,
        colorize=True
    )

    # 添加文件处理器（按日期轮转）
    logger.add(
        log_dir / "app_{time:YYYY-MM-DD}.log",
        format=file_format,
        level="DEBUG",
        rotation="00:00",  # 每天午夜轮转
        retention="30 days",  # 保留30天
        compression="zip",  # 压缩旧日志
        encoding="utf-8"
    )

    # 添加错误日志处理器
    logger.add(
        log_dir / "error_{time:YYYY-MM-DD}.log",
        format=file_format,
        level="ERROR",
        rotation="00:00",
        retention="90 days",
        compression="zip",
        encoding="utf-8"
    )

    logger.info(f"日志系统初始化完成，日志级别: {app_config.log_level}")
    return logger


def get_logger(name: str):
    """获取带模块名的 logger"""
    return logger.bind(module=name)
