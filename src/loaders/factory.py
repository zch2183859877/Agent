"""文档加载器工厂"""

from typing import Dict, Type, Optional
from loguru import logger

from .base import BaseLoader
from .confluence_loader import ConfluenceLoader
from .feishu_loader import FeishuLoader
from .local_loader import LocalLoader
from .code_loader import CodeLoader


class LoaderFactory:
    """文档加载器工厂类"""

    _loaders: Dict[str, Type[BaseLoader]] = {
        "confluence": ConfluenceLoader,
        "feishu": FeishuLoader,
        "local": LocalLoader,
        "code": CodeLoader,
    }

    _instances: Dict[str, BaseLoader] = {}

    @classmethod
    def get_loader(cls, loader_type: str, **kwargs) -> BaseLoader:
        """获取加载器实例

        Args:
            loader_type: 加载器类型
            **kwargs: 加载器参数

        Returns:
            加载器实例
        """
        loader_type = loader_type.lower()

        # 检查是否已存在实例
        if loader_type in cls._instances:
            return cls._instances[loader_type]

        # 检查类型是否支持
        if loader_type not in cls._loaders:
            raise ValueError(f"不支持的加载器类型: {loader_type}，支持的类型: {list(cls._loaders.keys())}")

        # 创建实例
        loader_class = cls._loaders[loader_type]
        instance = loader_class(**kwargs)
        cls._instances[loader_type] = instance

        logger.info(f"创建 {loader_type} 加载器实例")
        return instance

    @classmethod
    def register_loader(cls, name: str, loader_class: Type[BaseLoader]):
        """注册新的加载器类型

        Args:
            name: 加载器名称
            loader_class: 加载器类
        """
        cls._loaders[name.lower()] = loader_class
        logger.info(f"注册加载器类型: {name}")

    @classmethod
    def get_supported_types(cls) -> list:
        """获取支持的加载器类型列表"""
        return list(cls._loaders.keys())

    @classmethod
    async def close_all(cls):
        """关闭所有加载器实例"""
        for loader in cls._instances.values():
            if hasattr(loader, 'close'):
                await loader.close()
        cls._instances.clear()
        logger.info("关闭所有加载器实例")
