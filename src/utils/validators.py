"""输入验证工具"""

import re
from typing import Optional, Tuple


def validate_query(query: str, max_length: int = 1000) -> Tuple[bool, Optional[str]]:
    """验证查询文本

    Args:
        query: 查询文本
        max_length: 最大长度

    Returns:
        (是否有效, 错误信息)
    """
    if not query:
        return False, "查询不能为空"

    if not isinstance(query, str):
        return False, "查询必须是字符串"

    query = query.strip()

    if len(query) == 0:
        return False, "查询不能为空白"

    if len(query) > max_length:
        return False, f"查询长度不能超过 {max_length} 个字符"

    return True, None


def validate_session_id(session_id: Optional[str]) -> Tuple[bool, Optional[str]]:
    """验证会话 ID

    Args:
        session_id: 会话 ID

    Returns:
        (是否有效, 错误信息)
    """
    if session_id is None:
        return True, None  # 允许为空，系统会自动生成

    if not isinstance(session_id, str):
        return False, "会话 ID 必须是字符串"

    # UUID 格式验证
    uuid_pattern = re.compile(
        r'^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$',
        re.IGNORECASE
    )

    if not uuid_pattern.match(session_id):
        return False, "会话 ID 格式无效，应为 UUID 格式"

    return True, None


def validate_top_k(top_k: int) -> Tuple[bool, Optional[str]]:
    """验证 top_k 参数

    Args:
        top_k: 返回结果数量

    Returns:
        (是否有效, 错误信息)
    """
    if not isinstance(top_k, int):
        return False, "top_k 必须是整数"

    if top_k < 1:
        return False, "top_k 必须大于 0"

    if top_k > 20:
        return False, "top_k 不能超过 20"

    return True, None


def validate_source_type(source_type: str) -> Tuple[bool, Optional[str]]:
    """验证数据源类型

    Args:
        source_type: 数据源类型

    Returns:
        (是否有效, 错误信息)
    """
    supported_types = ["confluence", "feishu", "local", "code"]

    if not source_type:
        return False, "数据源类型不能为空"

    if source_type.lower() not in supported_types:
        return False, f"不支持的数据源类型: {source_type}，支持的类型: {supported_types}"

    return True, None
