# 工作日志智能体 (Record Agent) 设计文档

> 创建日期: 2026-03-12

## 概述

一个独立的工作日志记录智能体，支持：
- 每日自由文本日志记录
- 每周/每月自动生成总结报告
- OpenAI 兼容 API 接口
- 定时任务 + 手动触发

## 项目结构

```
record/
├── logs/                          # 日志数据目录
│   └── 2026/
│       ├── 03-March/              # 按月归档日志
│       │   ├── 2026-03-12.md
│       │   └── ...
│       ├── week-reports/          # 周报
│       │   ├── 2026-W10.md
│       │   └── 2026-W11.md
│       └── month-reports/         # 月报
│           └── 2026-03.md
├── src/
│   └── record_agent/
│       ├── __init__.py
│       ├── main.py                # 入口
│       ├── config.py              # 配置
│       ├── api/
│       │   ├── __init__.py
│       │   ├── server.py          # FastAPI 服务
│       │   └── openai_compat.py   # OpenAI 兼容层
│       ├── scheduler/
│       │   ├── __init__.py
│       │   └── jobs.py            # 定时任务
│       ├── storage/
│       │   ├── __init__.py
│       │   ├── reader.py          # 读取日志
│       │   └── writer.py          # 写入日志
│       └── summarizer/
│           ├── __init__.py
│           └── generator.py       # 生成总结
├── config.yaml
├── pyproject.toml
└── README.md
```

## API 接口设计

### OpenAI 兼容端点

| 端点 | 方法 | 说明 |
|------|------|------|
| `/v1/chat/completions` | POST | 主要交互接口 |
| `/v1/models` | GET | 列出可用模型 |

### 对话示例

```python
from openai import OpenAI

client = OpenAI(base_url="http://localhost:8080/v1", api_key="dummy")

# 记录今日日志
response = client.chat.completions.create(
    model="record-agent",
    messages=[{"role": "user", "content": "今天完成了日志智能体的设计，下午开了一个小时的项目会议"}]
)

# 生成周报
response = client.chat.completions.create(
    model="record-agent",
    messages=[{"role": "user", "content": "生成本周总结"}]
)

# 查询历史
response = client.chat.completions.create(
    model="record-agent",
    messages=[{"role": "user", "content": "上周做了什么？"}]
)
```

### 支持的对话意图

- **记录日志**：识别为当日工作内容，写入对应日期文件
- **生成周报/月报**：汇总指定时间范围，生成 Markdown 报告
- **查询历史**：检索并展示过往日志内容
- **修改日志**：编辑或补充已记录的内容

## 文件格式设计

### 每日日志 (`logs/2026/03-March/2026-03-12.md`)

```markdown
# 2026-03-12 周四

## 工作记录

今天完成了日志智能体的设计，下午开了一个小时的项目会议。

讨论了 Q1 的目标进度，确定了下周的优先级。

---
*记录时间: 2026-03-12 18:30*
```

### 周报 (`logs/2026/week-reports/2026-W11.md`)

```markdown
# 2026 年第 11 周工作总结

> 时间范围: 2026-03-09 ~ 2026-03-15

## 本周概要

本周主要完成了日志记录智能体的设计与开发...

## 主要工作

- 完成日志智能体需求调研与设计
- 参与项目进度会议
- ...

## 下周计划

- 完成智能体核心功能开发
- ...

---
*生成时间: 2026-03-15 20:00*
```

### 月报 (`logs/2026/month-reports/2026-03.md`)

```markdown
# 2026 年 3 月工作总结

## 月度概要

本月主要工作集中在...

## 各周回顾

- 第 10 周: ...
- 第 11 周: ...
- 第 12 周: ...
- 第 13 周: ...

## 关键成果

1. ...
2. ...

## 下月展望

- ...

---
*生成时间: 2026-03-31 20:00*
```

## 配置设计

### config.yaml

```yaml
# 服务配置
server:
  host: "127.0.0.1"
  port: 8080

# 日志存储路径
storage:
  logs_dir: "./logs"

# LLM 配置（用于生成总结）
llm:
  provider: "openai"  # openai / anthropic / ollama
  model: "gpt-4o-mini"
  api_key: "${OPENAI_API_KEY}"  # 从环境变量读取

# 定时任务
scheduler:
  enabled: true
  jobs:
    - name: "周报生成"
      cron: "0 20 * * 0"      # 每周日 20:00
      action: "weekly_summary"

    - name: "月报生成"
      cron: "0 20 28-31 * *"  # 每月最后几天 20:00
      action: "monthly_summary"
```

## 核心模块设计

### 存储模块 (`storage/`)

- `reader.py`：读取指定日期/日期范围的日志内容
- `writer.py`：追加或更新日志文件，自动创建目录结构

### 总结生成模块 (`summarizer/`)

- `generator.py`：调用 LLM API，根据日志内容生成周报/月报
- 支持多种 LLM 后端（OpenAI、Anthropic、Ollama 本地模型）

### API 模块 (`api/`)

- `server.py`：FastAPI 服务入口
- `openai_compat.py`：实现 OpenAI 兼容的 `/v1/chat/completions` 接口
- 意图识别：判断用户输入是记录日志、查询历史、还是生成总结

### 调度模块 (`scheduler/`)

- `jobs.py`：基于 APScheduler 的定时任务管理
- 支持启动/停止调度器

## 依赖项

```toml
dependencies = [
    "fastapi>=0.115.0",
    "uvicorn>=0.34.0",
    "apscheduler>=3.11.0",
    "openai>=1.0.0",
    "pyyaml>=6.0",
    "python-dateutil>=2.9.0",
]
```

## 使用方式

```bash
# 安装
cd record
uv sync

# 启动 API 服务
uv run record-agent

# 启动调度器（定时任务）
uv run record-agent scheduler start

# 同时启动 API 和调度器
uv run record-agent --with-scheduler
```
