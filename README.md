# Record Agent

工作日志记录智能体 - 自动记录、查询和生成工作周报/月报

## 功能列表

- **日志记录**: 通过自然语言记录每日工作内容
- **智能查询**: 查询本周、上周、本月、上个月的工作记录
- **周报生成**: 自动生成本周工作总结
- **月报生成**: 自动生成本月工作总结
- **定时任务**: 支持定时自动生成周报和月报
- **OpenAI 兼容 API**: 提供标准的 OpenAI API 接口

## 安装说明

### 环境要求

- Python >= 3.12
- uv 包管理器

### 安装步骤

1. 克隆项目
```bash
git clone <repository-url>
cd record
```

2. 安装依赖
```bash
uv sync
```

3. 配置环境变量
```bash
cp .env.example .env
# 编辑 .env 文件，设置 OPENAI_API_KEY
```

## 配置说明

配置文件 `config.yaml`:

```yaml
server:
  host: "127.0.0.1"
  port: 8080

storage:
  logs_dir: "./logs"

llm:
  provider: "openai"
  model: "gpt-4o-mini"
  api_key_env: "OPENAI_API_KEY"

scheduler:
  enabled: true
  jobs:
    - name: "周报生成"
      cron: "0 20 * * 0"
      action: "weekly_summary"
    - name: "月报生成"
      cron: "0 20 28-31 * *"
      action: "monthly_summary"
```

### 配置项说明

| 配置项 | 说明 | 默认值 |
|--------|------|--------|
| server.host | 服务绑定地址 | 127.0.0.1 |
| server.port | 服务端口 | 8080 |
| storage.logs_dir | 日志存储目录 | ./logs |
| llm.provider | LLM 提供商 | openai |
| llm.model | 模型名称 | gpt-4o-mini |
| llm.api_key_env | API Key 环境变量名 | OPENAI_API_KEY |
| scheduler.enabled | 是否启用调度器 | true |

## 使用示例

### CLI 命令

```bash
# 启动 API 服务
uv run record-agent serve

# 启动 API 服务（带调度器）
uv run record-agent serve --with-scheduler

# 指定端口启动
uv run record-agent serve --port 3000

# 启动调度器
uv run record-agent scheduler-cmd

# 快速记录日志
uv run record-agent record "今天完成了项目设计"

# 生成周报
uv run record-agent report --type week

# 生成月报
uv run record-agent report --type month
```

### API 使用

启动服务后，可以通过 OpenAI 兼容的 API 进行交互：

```python
import openai

client = openai.OpenAI(
    api_key="any-key",
    base_url="http://127.0.0.1:8080/v1"
)

# 记录日志
response = client.chat.completions.create(
    model="record-agent",
    messages=[{"role": "user", "content": "今天完成了用户认证模块的开发"}]
)
print(response.choices[0].message.content)

# 查询本周
response = client.chat.completions.create(
    model="record-agent",
    messages=[{"role": "user", "content": "本周做了什么"}]
)
print(response.choices[0].message.content)

# 生成周报
response = client.chat.completions.create(
    model="record-agent",
    messages=[{"role": "user", "content": "生成本周总结"}]
)
print(response.choices[0].message.content)
```

### cURL 示例

```bash
# 记录日志
curl -X POST http://127.0.0.1:8080/v1/chat/completions \
  -H "Content-Type: application/json" \
  -d '{
    "model": "record-agent",
    "messages": [{"role": "user", "content": "今天完成了API接口开发"}]
  }'

# 生成周报
curl -X POST http://127.0.0.1:8080/v1/chat/completions \
  -H "Content-Type: application/json" \
  -d '{
    "model": "record-agent",
    "messages": [{"role": "user", "content": "生成本周总结"}]
  }'
```

## 目录结构

```
record/
├── src/
│   └── record_agent/
│       ├── __init__.py          # 包初始化
│       ├── config.py            # 配置管理
│       ├── main.py              # CLI 入口
│       ├── api/
│       │   ├── __init__.py
│       │   ├── agent.py         # 智能体核心逻辑
│       │   ├── server.py        # FastAPI 服务器
│       │   └── openai_compat.py # OpenAI 兼容接口
│       ├── storage/
│       │   ├── __init__.py
│       │   ├── writer.py        # 日志写入
│       │   └── reader.py        # 日志读取
│       ├── summarizer/
│       │   ├── __init__.py
│       │   └── generator.py     # 报告生成
│       └── scheduler/
│           ├── __init__.py
│           └── jobs.py          # 定时任务
├── tests/
│   ├── __init__.py
│   ├── test_config.py
│   ├── test_storage_writer.py
│   ├── test_storage_reader.py
│   ├── test_summarizer.py
│   ├── test_api_agent.py
│   ├── test_api_server.py
│   ├── test_scheduler.py
│   ├── test_main.py
│   └── test_integration.py      # 集成测试
├── logs/                        # 日志存储目录
├── docs/                        # 文档目录
├── config.yaml                  # 配置文件
├── .env.example                 # 环境变量示例
├── pyproject.toml               # 项目配置
└── README.md                    # 项目说明
```

## 支持的意图

智能体会自动识别以下意图：

| 意图 | 关键词示例 |
|------|-----------|
| 记录日志 | 今天、今日、完成了、做了、记录 |
| 周报 | 周报、本周总结、本周、周总结 |
| 月报 | 月报、本月总结、本月、月总结 |
| 查询 | 上周、上个月、查询、查看、有什么、历史 |
| 帮助 | 帮助 |

## 开发

### 运行测试

```bash
# 运行所有测试
uv run pytest -v

# 运行特定测试
uv run pytest tests/test_integration.py -v
```

### 代码风格

项目使用 Python 3.12+ 特性，包括类型注解和数据类。

## License

MIT
