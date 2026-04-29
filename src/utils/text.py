"""文本处理工具"""

from typing import Optional
import tiktoken


def truncate_text(text: str, max_length: int = 1000, suffix: str = "...") -> str:
    """截断文本

    Args:
        text: 原始文本
        max_length: 最大长度
        suffix: 截断后缀

    Returns:
        截断后的文本
    """
    if len(text) <= max_length:
        return text
    return text[:max_length - len(suffix)] + suffix


def clean_text(text: str) -> str:
    """清理文本

    Args:
        text: 原始文本

    Returns:
        清理后的文本
    """
    if not text:
        return ""

    # 移除多余空白
    lines = text.split('\n')
    cleaned_lines = []

    for line in lines:
        stripped = line.strip()
        if stripped:
            cleaned_lines.append(stripped)

    return '\n'.join(cleaned_lines)


def count_tokens(text: str, model: str = "gpt-4") -> int:
    """计算文本的 token 数量

    Args:
        text: 文本内容
        model: 模型名称

    Returns:
        token 数量
    """
    try:
        encoding = tiktoken.encoding_for_model(model)
        return len(encoding.encode(text))
    except Exception:
        # 备用估算方法：约4个字符对应1个token
        return len(text) // 4


def split_text_into_chunks(
    text: str,
    chunk_size: int = 1000,
    chunk_overlap: int = 200,
    separator: str = "\n"
) -> list:
    """将文本分割为块

    Args:
        text: 原始文本
        chunk_size: 块大小（字符数）
        chunk_overlap: 重叠大小
        separator: 分隔符

    Returns:
        文本块列表
    """
    if not text:
        return []

    if len(text) <= chunk_size:
        return [text]

    chunks = []
    start = 0

    while start < len(text):
        end = start + chunk_size

        # 尝试在分隔符处断开
        if end < len(text):
            last_sep = text.rfind(separator, start + chunk_size // 2, end)
            if last_sep != -1:
                end = last_sep + len(separator)

        chunk = text[start:end].strip()
        if chunk:
            chunks.append(chunk)

        start = end - chunk_overlap

    return chunks


def extract_keywords(text: str, max_keywords: int = 10) -> list:
    """提取文本关键词（简单实现）

    Args:
        text: 文本内容
        max_keywords: 最大关键词数量

    Returns:
        关键词列表
    """
    import re
    from collections import Counter

    # 简单的分词（按空格和标点）
    words = re.findall(r'[\w一-鿿]+', text.lower())

    # 过滤停用词（简化版）
    stop_words = {
        '的', '了', '在', '是', '我', '有', '和', '就', '不', '人', '都', '一', '一个',
        '上', '也', '很', '到', '说', '要', '去', '你', '会', '着', '没有', '看', '好',
        'the', 'a', 'an', 'is', 'are', 'was', 'were', 'be', 'been', 'being',
        'have', 'has', 'had', 'do', 'does', 'did', 'will', 'would', 'could',
        'should', 'may', 'might', 'can', 'shall', 'to', 'of', 'in', 'for',
        'on', 'with', 'at', 'by', 'from', 'as', 'into', 'through', 'during',
        'before', 'after', 'above', 'below', 'between', 'and', 'but', 'or',
        'not', 'no', 'nor', 'so', 'yet', 'both', 'either', 'neither',
    }

    # 过滤并计数
    filtered_words = [w for w in words if w not in stop_words and len(w) > 1]
    word_counts = Counter(filtered_words)

    return [word for word, _ in word_counts.most_common(max_keywords)]
