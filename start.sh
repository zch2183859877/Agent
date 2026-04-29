#!/bin/bash

# RAG Knowledge Agent 启动脚本

set -e

echo "=========================================="
echo "RAG Knowledge Agent 启动脚本"
echo "=========================================="

# 检查 Python 版本
python_version=$(python --version 2>&1)
echo "Python 版本: $python_version"

# 检查依赖
echo "检查依赖..."
if ! command -v pip &> /dev/null; then
    echo "错误: pip 未安装"
    exit 1
fi

# 安装依赖
echo "安装依赖..."
pip install -r requirements.txt

# 检查 .env 文件
if [ ! -f .env ]; then
    echo "警告: .env 文件不存在"
    echo "正在从 .env.example 创建 .env 文件..."
    cp .env.example .env
    echo "请编辑 .env 文件配置您的 API 密钥"
    echo ""
fi

# 创建必要的目录
echo "创建必要的目录..."
mkdir -p data/chroma_db
mkdir -p data/faiss_index
mkdir -p logs

# 启动服务
echo "启动服务..."
echo "API 文档将在 http://localhost:8000/docs 可用"
echo ""

python main.py
