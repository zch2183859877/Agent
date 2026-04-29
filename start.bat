@echo off
REM RAG Knowledge Agent 启动脚本 (Windows)

echo ==========================================
echo RAG Knowledge Agent 启动脚本
echo ==========================================

REM 检查 Python 版本
python --version
if errorlevel 1 (
    echo 错误: Python 未安装或未添加到 PATH
    pause
    exit /b 1
)

REM 检查依赖
echo 检查依赖...

REM 安装依赖
echo 安装依赖...
pip install -r requirements.txt
if errorlevel 1 (
    echo 错误: 安装依赖失败
    pause
    exit /b 1
)

REM 检查 .env 文件
if not exist .env (
    echo 警告: .env 文件不存在
    echo 正在从 .env.example 创建 .env 文件...
    copy .env.example .env
    echo 请编辑 .env 文件配置您的 API 密钥
    echo.
)

REM 创建必要的目录
echo 创建必要的目录...
if not exist data\chroma_db mkdir data\chroma_db
if not exist data\faiss_index mkdir data\faiss_index
if not exist logs mkdir logs

REM 启动服务
echo 启动服务...
echo API 文档将在 http://localhost:8000/docs 可用
echo.

python main.py

pause
