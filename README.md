# RAG Knowledge Agent

智能知识库问答与文档维护系统

## 项目简介

RAG Knowledge Agent 是一个基于检索增强生成（RAG）架构的智能问答系统，包含三个核心 Agent：

1. **检索 Agent** - 从多源数据进行相似性搜索
2. **推理 Agent** - 基于检索结果进行多轮长链推理
3. **维护 Agent** - 定期检测文档过期并同步更新

## 核心功能

- 多源文档加载（Confluence、飞书、本地文件、代码仓库）
- 向量存储与检索（支持 ChromaDB 和 FAISS）
- 多轮对话与上下文管理
- 智能问答与推理
- 文档维护与同步
- RESTful API 接口

## 项目结构

```
rag-knowledge-agent/
├── config/                 # 配置文件
│   ├── __init__.py
│   └── settings.py
├── src/                    # 源代码
│   ├── agents/            # Agent 模块
│   │   ├── base.py
│   │   ├── retrieval_agent.py
│   │   ├── reasoning_agent.py
│   │   ├── maintenance_agent.py
│   │   └── coordinator.py
│   ├── loaders/           # 文档加载器
│   │   ├── base.py
│   │   ├── confluence_loader.py
│   │   ├── feishu_loader.py
│   │   ├── local_loader.py
│   │   ├── code_loader.py
│   │   └── factory.py
│   ├── vectorstore/       # 向量存储
│   │   ├── base.py
│   │   ├── chroma_store.py
│   │   ├── faiss_store.py
│   │   └── factory.py
│   ├── utils/             # 工具函数
│   │   ├── logger.py
│   │   ├── text.py
│   │   └── validators.py
│   └── api.py             # FastAPI 接口
├── tests/                 # 测试文件
├── data/                  # 数据目录
├── logs/                  # 日志目录
├── main.py                # 主程序入口
├── requirements.txt       # 依赖包
└── .env.example          # 环境变量示例
```

## 快速开始

### 1. 安装依赖

```bash
pip install -r requirements.txt
```

### 2. 配置环境变量

复制 `.env.example` 为 `.env` 并填写配置：

```bash
cp .env.example .env
```

主要配置项：

- `ANTHROPIC_API_KEY` - Anthropic API 密钥（推理 Agent 使用）
- `OPENAI_API_KEY` - OpenAI API 密钥（嵌入模型使用）
- `VECTOR_DB_TYPE` - 向量数据库类型（chroma 或 faiss）

### 3. 启动服务

```bash
python main.py
```

服务将在 `http://localhost:8000` 启动。

### 4. 访问 API 文档

启动后访问 `http://localhost:8000/docs` 查看 Swagger API 文档。

## API 接口

### 问答接口

```bash
POST /ask
```

请求示例：

```json
{
  "question": "什么是 Python？",
  "session_id": "optional-session-id",
  "top_k": 5,
  "use_expansion": false
}
```

响应示例：

```json
{
  "success": true,
  "answer": "Python 是一种高级编程语言...",
  "session_id": "session-id",
  "confidence": 0.9,
  "sources": ["confluence", "local"],
  "follow_up_questions": ["Python 有哪些应用场景？"],
  "processing_time": 2.5,
  "token_usage": {
    "reasoning_tokens": 300,
    "total_tokens": 500
  }
}
```

### 文档导入接口

```bash
POST /ingest
```

请求示例：

```json
{
  "source_type": "local",
  "directory": "./data",
  "recursive": true
}
```

### 维护接口

```bash
POST /maintenance
```

请求示例：

```json
{
  "check_staleness": true,
  "sync_sources": false
}
```

## 使用示例

### Python 客户端

```python
import httpx

# 问答
response = httpx.post(
    "http://localhost:8000/ask",
    json={"question": "什么是机器学习？"}
)
print(response.json()["answer"])

# 导入文档
response = httpx.post(
    "http://localhost:8000/ingest",
    json={"source_type": "local", "directory": "./docs"}
)
print(response.json())

# 运行维护
response = httpx.post(
    "http://localhost:8000/maintenance",
    json={"check_staleness": true}
)
print(response.json()["report"])
```

### cURL 示例

```bash
# 问答
curl -X POST http://localhost:8000/ask \
  -H "Content-Type: application/json" \
  -d '{"question": "什么是 Python？"}'

# 导入文档
curl -X POST http://localhost:8000/ingest \
  -H "Content-Type: application/json" \
  -d '{"source_type": "local", "directory": "./data"}'
```

## 运行测试

```bash
# 运行所有测试
pytest

# 运行特定测试
pytest tests/test_agents.py

# 运行带覆盖率的测试
pytest --cov=src
```

## 配置说明

### 向量数据库配置

| 配置项 | 说明 | 默认值 |
|--------|------|--------|
| VECTOR_DB_TYPE | 向量数据库类型 | chroma |
| CHROMA_PERSIST_DIR | ChromaDB 持久化目录 | ./data/chroma_db |
| FAISS_INDEX_PATH | FAISS 索引路径 | ./data/faiss_index |

### LLM 配置

| 配置项 | 说明 | 默认值 |
|--------|------|--------|
| ANTHROPIC_API_KEY | Anthropic API 密钥 | - |
| ANTHROPIC_MODEL | Anthropic 模型 | claude-sonnet-4-20250514 |
| OPENAI_API_KEY | OpenAI API 密钥 | - |
| OPENAI_EMBEDDING_MODEL | 嵌入模型 | text-embedding-3-small |

### 维护配置

| 配置项 | 说明 | 默认值 |
|--------|------|--------|
| MAINTENANCE_CRON_HOUR | 维护任务执行小时 | 2 |
| MAINTENANCE_CRON_MINUTE | 维护任务执行分钟 | 0 |
| DOC_STALENESS_DAYS | 文档过期天数 | 30 |

## 扩展开发

### 添加新的数据源

1. 在 `src/loaders/` 创建新的加载器类
2. 继承 `BaseLoader` 基类
3. 实现 `load` 和 `load_single` 方法
4. 在 `LoaderFactory` 中注册

### 添加新的向量存储

1. 在 `src/vectorstore/` 创建新的存储类
2. 继承 `BaseVectorStore` 基类
3. 实现所有抽象方法
4. 在 `VectorStoreFactory` 中注册

## 常见问题

### Q: 如何切换向量数据库？

在 `.env` 文件中设置 `VECTOR_DB_TYPE` 为 `chroma` 或 `faiss`。

### Q: 如何添加自定义文档类型？

继承 `BaseLoader` 类并实现加载逻辑，然后在 `LoaderFactory` 中注册。

### Q: 如何调整检索数量？

在问答请求中设置 `top_k` 参数，默认为 5。

## 许可证

MIT License

## 贡献

欢迎提交 Issue 和 Pull Request！
