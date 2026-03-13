# Record Agent 实现计划

> **For Claude:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**Goal:** 构建一个独立的工作日志记录智能体，支持每日日志记录、周/月自动总结、OpenAI 兼容 API。

**Architecture:** 采用 FastAPI 提供 OpenAI 兼容接口，APScheduler 处理定时任务，纯 Markdown 文件存储日志数据，LLM 生成总结报告。

**Tech Stack:** Python 3.12+, FastAPI, Uvicorn, APScheduler, OpenAI SDK, PyYAML

---

## Task 1: 项目初始化

**Files:**
- Create: `pyproject.toml`
- Create: `config.yaml`
- Create: `src/record_agent/__init__.py`
- Create: `.python-version`
- Create: `.env.example`

**Step 1: 创建 pyproject.toml**

```toml
[project]
name = "record-agent"
version = "0.1.0"
description = "工作日志记录智能体"
readme = "README.md"
requires-python = ">=3.12"
dependencies = [
    "fastapi>=0.115.0",
    "uvicorn>=0.34.0",
    "apscheduler>=3.11.0",
    "openai>=1.0.0",
    "pyyaml>=6.0",
    "python-dateutil>=2.9.0",
]

[project.scripts]
record-agent = "record_agent.main:main"

[build-system]
requires = ["hatchling"]
build-backend = "hatchling.build"
```

**Step 2: 创建 .python-version**

```
3.12
```

**Step 3: 创建 config.yaml**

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

**Step 4: 创建 .env.example**

```
OPENAI_API_KEY=sk-xxx
```

**Step 5: 创建 src/record_agent/__init__.py**

```python
"""Record Agent - 工作日志记录智能体"""

__version__ = "0.1.0"
```

**Step 6: 安装依赖**

Run: `uv sync`
Expected: 依赖安装成功

**Step 7: Commit**

```bash
git add pyproject.toml config.yaml .python-version .env.example src/record_agent/__init__.py
git commit -m "feat: 项目初始化"
```

---

## Task 2: 配置模块

**Files:**
- Create: `src/record_agent/config.py`
- Create: `tests/test_config.py`

**Step 1: 创建测试文件**

```python
# tests/test_config.py
import pytest
from pathlib import Path
from record_agent.config import Config, load_config


def test_load_config_default():
    """测试加载默认配置"""
    config = load_config()
    assert config.server.host == "127.0.0.1"
    assert config.server.port == 8080
    assert config.storage.logs_dir == "./logs"


def test_config_logs_dir_resolved():
    """测试日志目录路径解析"""
    config = load_config()
    # logs_dir 应该可以转换为 Path
    path = Path(config.storage.logs_dir)
    assert isinstance(path, Path)
```

**Step 2: 运行测试验证失败**

Run: `uv run pytest tests/test_config.py -v`
Expected: FAIL - 模块不存在

**Step 3: 创建配置模块**

```python
# src/record_agent/config.py
"""配置管理模块"""

from dataclasses import dataclass, field
from pathlib import Path
from typing import Optional
import os
import yaml


@dataclass
class ServerConfig:
    host: str = "127.0.0.1"
    port: int = 8080


@dataclass
class StorageConfig:
    logs_dir: str = "./logs"


@dataclass
class LLMConfig:
    provider: str = "openai"
    model: str = "gpt-4o-mini"
    api_key_env: str = "OPENAI_API_KEY"

    @property
    def api_key(self) -> Optional[str]:
        return os.getenv(self.api_key_env)


@dataclass
class SchedulerJobConfig:
    name: str
    cron: str
    action: str


@dataclass
class SchedulerConfig:
    enabled: bool = True
    jobs: list[SchedulerJobConfig] = field(default_factory=list)


@dataclass
class Config:
    server: ServerConfig = field(default_factory=ServerConfig)
    storage: StorageConfig = field(default_factory=StorageConfig)
    llm: LLMConfig = field(default_factory=LLMConfig)
    scheduler: SchedulerConfig = field(default_factory=SchedulerConfig)


def load_config(config_path: str = "config.yaml") -> Config:
    """加载配置文件"""
    path = Path(config_path)
    if not path.exists():
        return Config()

    with open(path, "r", encoding="utf-8") as f:
        data = yaml.safe_load(f) or {}

    server = ServerConfig(**data.get("server", {}))
    storage = StorageConfig(**data.get("storage", {}))
    llm = LLMConfig(**data.get("llm", {}))

    scheduler_data = data.get("scheduler", {})
    jobs = [
        SchedulerJobConfig(**job)
        for job in scheduler_data.get("jobs", [])
    ]
    scheduler = SchedulerConfig(
        enabled=scheduler_data.get("enabled", True),
        jobs=jobs
    )

    return Config(server=server, storage=storage, llm=llm, scheduler=scheduler)
```

**Step 4: 创建 tests/__init__.py**

```python
# tests/__init__.py
```

**Step 5: 运行测试验证通过**

Run: `uv run pytest tests/test_config.py -v`
Expected: PASS

**Step 6: Commit**

```bash
git add src/record_agent/config.py tests/test_config.py tests/__init__.py
git commit -m "feat: 添加配置模块"
```

---

## Task 3: 存储模块 - Writer

**Files:**
- Create: `src/record_agent/storage/__init__.py`
- Create: `src/record_agent/storage/writer.py`
- Create: `tests/test_storage_writer.py`

**Step 1: 创建测试文件**

```python
# tests/test_storage_writer.py
import pytest
from pathlib import Path
import tempfile
import os
from record_agent.storage.writer import LogWriter
from datetime import date


def test_get_log_path():
    """测试日志路径生成"""
    with tempfile.TemporaryDirectory() as tmpdir:
        writer = LogWriter(tmpdir)
        path = writer.get_log_path(date(2026, 3, 12))
        expected = Path(tmpdir) / "2026" / "03-March" / "2026-03-12.md"
        assert path == expected


def test_write_daily_log_creates_file():
    """测试写入日志创建文件"""
    with tempfile.TemporaryDirectory() as tmpdir:
        writer = LogWriter(tmpdir)
        writer.write_daily_log(date(2026, 3, 12), "今天完成了设计")

        path = writer.get_log_path(date(2026, 3, 12))
        assert path.exists()

        content = path.read_text(encoding="utf-8")
        assert "今天完成了设计" in content
        assert "2026-03-12" in content


def test_append_daily_log():
    """测试追加日志内容"""
    with tempfile.TemporaryDirectory() as tmpdir:
        writer = LogWriter(tmpdir)
        writer.write_daily_log(date(2026, 3, 12), "第一段内容")
        writer.write_daily_log(date(2026, 3, 12), "第二段内容")

        path = writer.get_log_path(date(2026, 3, 12))
        content = path.read_text(encoding="utf-8")
        assert "第一段内容" in content
        assert "第二段内容" in content


def test_write_report():
    """测试写入周报/月报"""
    with tempfile.TemporaryDirectory() as tmpdir:
        writer = LogWriter(tmpdir)
        writer.write_report("week", "2026-W11", "# 第11周总结\n\n内容...")

        path = Path(tmpdir) / "2026" / "week-reports" / "2026-W11.md"
        assert path.exists()
        assert "第11周总结" in path.read_text(encoding="utf-8")
```

**Step 2: 运行测试验证失败**

Run: `uv run pytest tests/test_storage_writer.py -v`
Expected: FAIL - 模块不存在

**Step 3: 创建 storage/__init__.py**

```python
# src/record_agent/storage/__init__.py
"""存储模块"""

from .writer import LogWriter
from .reader import LogReader

__all__ = ["LogWriter", "LogReader"]
```

**Step 4: 创建 writer.py**

```python
# src/record_agent/storage/writer.py
"""日志写入模块"""

from datetime import date, datetime
from pathlib import Path
from typing import Literal


class LogWriter:
    """日志写入器"""

    MONTH_NAMES = {
        1: "January", 2: "February", 3: "March", 4: "April",
        5: "May", 6: "June", 7: "July", 8: "August",
        9: "September", 10: "October", 11: "November", 12: "December"
    }

    WEEKDAY_NAMES = ["周一", "周二", "周三", "周四", "周五", "周六", "周日"]

    def __init__(self, logs_dir: str):
        self.logs_dir = Path(logs_dir)

    def get_log_path(self, d: date) -> Path:
        """获取日志文件路径"""
        month_name = self.MONTH_NAMES[d.month]
        return (
            self.logs_dir
            / str(d.year)
            / f"{d.month:02d}-{month_name}"
            / f"{d}.md"
        )

    def _ensure_dir(self, path: Path) -> None:
        """确保目录存在"""
        path.parent.mkdir(parents=True, exist_ok=True)

    def write_daily_log(self, d: date, content: str) -> Path:
        """写入每日日志"""
        path = self.get_log_path(d)
        self._ensure_dir(path)

        if path.exists():
            # 追加内容
            existing = path.read_text(encoding="utf-8")
            # 在 --- 时间戳之前插入新内容
            if "---" in existing:
                parts = existing.rsplit("---", 1)
                new_content = f"{parts[0].rstrip()}\n\n{content}\n\n---{parts[1]}"
            else:
                new_content = f"{existing}\n\n{content}"
            path.write_text(new_content, encoding="utf-8")
        else:
            # 创建新文件
            weekday = self.WEEKDAY_NAMES[d.weekday()]
            header = f"# {d} {weekday}\n\n## 工作记录\n\n"
            timestamp = datetime.now().strftime("%Y-%m-%d %H:%M")
            footer = f"\n\n---\n*记录时间: {timestamp}*"
            path.write_text(f"{header}{content}{footer}", encoding="utf-8")

        return path

    def write_report(
        self,
        report_type: Literal["week", "month"],
        name: str,
        content: str
    ) -> Path:
        """写入周报或月报"""
        dir_name = "week-reports" if report_type == "week" else "month-reports"
        # 从 name 解析年份 (如 "2026-W11" 或 "2026-03")
        year = name.split("-")[0]

        path = self.logs_dir / year / dir_name / f"{name}.md"
        self._ensure_dir(path)
        path.write_text(content, encoding="utf-8")
        return path
```

**Step 5: 运行测试验证通过**

Run: `uv run pytest tests/test_storage_writer.py -v`
Expected: PASS

**Step 6: Commit**

```bash
git add src/record_agent/storage/ tests/test_storage_writer.py
git commit -m "feat: 添加日志写入模块"
```

---

## Task 4: 存储模块 - Reader

**Files:**
- Create: `src/record_agent/storage/reader.py`
- Create: `tests/test_storage_reader.py`

**Step 1: 创建测试文件**

```python
# tests/test_storage_reader.py
import pytest
from pathlib import Path
import tempfile
from record_agent.storage.reader import LogReader
from record_agent.storage.writer import LogWriter
from datetime import date, timedelta


def test_read_daily_log():
    """测试读取日志"""
    with tempfile.TemporaryDirectory() as tmpdir:
        writer = LogWriter(tmpdir)
        writer.write_daily_log(date(2026, 3, 12), "测试内容")

        reader = LogReader(tmpdir)
        content = reader.read_daily_log(date(2026, 3, 12))
        assert content is not None
        assert "测试内容" in content


def test_read_nonexistent_log():
    """测试读取不存在的日志"""
    with tempfile.TemporaryDirectory() as tmpdir:
        reader = LogReader(tmpdir)
        content = reader.read_daily_log(date(2026, 3, 12))
        assert content is None


def test_read_date_range():
    """测试读取日期范围"""
    with tempfile.TemporaryDirectory() as tmpdir:
        writer = LogWriter(tmpdir)
        writer.write_daily_log(date(2026, 3, 10), "10日内容")
        writer.write_daily_log(date(2026, 3, 12), "12日内容")
        writer.write_daily_log(date(2026, 3, 15), "15日内容")

        reader = LogReader(tmpdir)
        logs = reader.read_date_range(date(2026, 3, 9), date(2026, 3, 13))

        # 应该包含 10 日和 12 日
        assert len(logs) == 2
        dates = [log[0] for log in logs]
        assert date(2026, 3, 10) in dates
        assert date(2026, 3, 12) in dates


def test_read_report():
    """测试读取周报/月报"""
    with tempfile.TemporaryDirectory() as tmpdir:
        writer = LogWriter(tmpdir)
        writer.write_report("week", "2026-W11", "# 周报内容")

        reader = LogReader(tmpdir)
        content = reader.read_report("week", "2026-W11")
        assert content is not None
        assert "周报内容" in content
```

**Step 2: 运行测试验证失败**

Run: `uv run pytest tests/test_storage_reader.py -v`
Expected: FAIL - 模块不存在

**Step 3: 创建 reader.py**

```python
# src/record_agent/storage/reader.py
"""日志读取模块"""

from datetime import date, timedelta
from pathlib import Path
from typing import Optional
from .writer import LogWriter


class LogReader:
    """日志读取器"""

    def __init__(self, logs_dir: str):
        self.logs_dir = Path(logs_dir)
        self.writer = LogWriter(logs_dir)

    def read_daily_log(self, d: date) -> Optional[str]:
        """读取指定日期的日志"""
        path = self.writer.get_log_path(d)
        if path.exists():
            return path.read_text(encoding="utf-8")
        return None

    def read_date_range(self, start: date, end: date) -> list[tuple[date, str]]:
        """读取日期范围内的所有日志"""
        logs = []
        current = start
        while current <= end:
            content = self.read_daily_log(current)
            if content:
                logs.append((current, content))
            current += timedelta(days=1)
        return logs

    def read_report(self, report_type: str, name: str) -> Optional[str]:
        """读取周报或月报"""
        dir_name = "week-reports" if report_type == "week" else "month-reports"
        year = name.split("-")[0]
        path = self.logs_dir / year / dir_name / f"{name}.md"
        if path.exists():
            return path.read_text(encoding="utf-8")
        return None

    def get_week_bounds(self, d: date) -> tuple[date, date]:
        """获取指定日期所在周的起止日期（周一到周日）"""
        # weekday(): 周一=0, 周日=6
        start = d - timedelta(days=d.weekday())
        end = start + timedelta(days=6)
        return start, end

    def get_month_bounds(self, d: date) -> tuple[date, date]:
        """获取指定日期所在月的起止日期"""
        start = d.replace(day=1)
        # 下个月的第一天减一天
        if d.month == 12:
            next_month = d.replace(year=d.year + 1, month=1, day=1)
        else:
            next_month = d.replace(month=d.month + 1, day=1)
        end = next_month - timedelta(days=1)
        return start, end
```

**Step 4: 运行测试验证通过**

Run: `uv run pytest tests/test_storage_reader.py -v`
Expected: PASS

**Step 5: Commit**

```bash
git add src/record_agent/storage/reader.py tests/test_storage_reader.py
git commit -m "feat: 添加日志读取模块"
```

---

## Task 5: 总结生成模块

**Files:**
- Create: `src/record_agent/summarizer/__init__.py`
- Create: `src/record_agent/summarizer/generator.py`
- Create: `tests/test_summarizer.py`

**Step 1: 创建测试文件**

```python
# tests/test_summarizer.py
import pytest
from unittest.mock import Mock, patch
from record_agent.summarizer.generator import SummaryGenerator
from datetime import date


def test_format_logs_for_summary():
    """测试日志格式化"""
    logs = [
        (date(2026, 3, 10), "# 2026-03-10\n\n## 工作记录\n\n完成了A任务"),
        (date(2026, 3, 11), "# 2026-03-11\n\n## 工作记录\n\n完成了B任务"),
    ]

    generator = SummaryGenerator.__new__(SummaryGenerator)
    formatted = generator._format_logs(logs)
    assert "2026-03-10" in formatted
    assert "完成了A任务" in formatted
    assert "2026-03-11" in formatted


@patch("record_agent.summarizer.generator.OpenAI")
def test_generate_weekly_summary(mock_openai):
    """测试生成周报"""
    mock_client = Mock()
    mock_openai.return_value = mock_client
    mock_client.chat.completions.create.return_value = Mock(
        choices=[Mock(message=Mock(content="生成的周报内容"))]
    )

    generator = SummaryGenerator(
        provider="openai",
        model="gpt-4o-mini",
        api_key="test-key"
    )

    logs = [(date(2026, 3, 10), "内容A")]
    result = generator.generate_weekly_summary(logs, date(2026, 3, 9), date(2026, 3, 15))

    assert result == "生成的周报内容"
    mock_client.chat.completions.create.assert_called_once()
```

**Step 2: 运行测试验证失败**

Run: `uv run pytest tests/test_summarizer.py -v`
Expected: FAIL - 模块不存在

**Step 3: 创建 summarizer/__init__.py**

```python
# src/record_agent/summarizer/__init__.py
"""总结生成模块"""

from .generator import SummaryGenerator

__all__ = ["SummaryGenerator"]
```

**Step 4: 创建 generator.py**

```python
# src/record_agent/storage/generator.py
"""总结生成模块"""

from datetime import date
from typing import Optional
from openai import OpenAI


class SummaryGenerator:
    """总结生成器"""

    WEEKLY_PROMPT = """请根据以下本周工作日志，生成一份简洁的周报。

本周日志:
{logs}

时间范围: {start} 至 {end}

请按以下格式输出:

# {year} 年第 {week} 周工作总结

> 时间范围: {start} ~ {end}

## 本周概要

[2-3句话总结本周主要工作]

## 主要工作

- [工作项1]
- [工作项2]
- ...

## 下周计划

- [计划项1]
- ...

---
*生成时间: {timestamp}*
"""

    MONTHLY_PROMPT = """请根据以下本月工作日志，生成一份简洁的月报。

本月日志:
{logs}

时间范围: {start} 至 {end}

请按以下格式输出:

# {year} 年 {month} 月工作总结

## 月度概要

[3-5句话总结本月主要工作]

## 各周回顾

- 第 X 周: ...
- ...

## 关键成果

1. ...
2. ...

## 下月展望

- ...

---
*生成时间: {timestamp}*
"""

    def __init__(
        self,
        provider: str = "openai",
        model: str = "gpt-4o-mini",
        api_key: Optional[str] = None,
        base_url: Optional[str] = None
    ):
        self.provider = provider
        self.model = model
        self.client = OpenAI(api_key=api_key, base_url=base_url)

    def _format_logs(self, logs: list[tuple[date, str]]) -> str:
        """格式化日志用于总结"""
        parts = []
        for d, content in logs:
            parts.append(f"### {d}\n\n{content}")
        return "\n\n".join(parts)

    def _get_week_number(self, d: date) -> int:
        """获取周数"""
        return d.isocalendar()[1]

    def generate_weekly_summary(
        self,
        logs: list[tuple[date, str]],
        start: date,
        end: date
    ) -> str:
        """生成周报"""
        from datetime import datetime

        formatted_logs = self._format_logs(logs)
        prompt = self.WEEKLY_PROMPT.format(
            logs=formatted_logs,
            start=start,
            end=end,
            year=start.year,
            week=self._get_week_number(start),
            timestamp=datetime.now().strftime("%Y-%m-%d %H:%M")
        )

        response = self.client.chat.completions.create(
            model=self.model,
            messages=[{"role": "user", "content": prompt}]
        )

        return response.choices[0].message.content

    def generate_monthly_summary(
        self,
        logs: list[tuple[date, str]],
        start: date,
        end: date
    ) -> str:
        """生成月报"""
        from datetime import datetime

        formatted_logs = self._format_logs(logs)
        prompt = self.MONTHLY_PROMPT.format(
            logs=formatted_logs,
            start=start,
            end=end,
            year=start.year,
            month=start.month,
            timestamp=datetime.now().strftime("%Y-%m-%d %H:%M")
        )

        response = self.client.chat.completions.create(
            model=self.model,
            messages=[{"role": "user", "content": prompt}]
        )

        return response.choices[0].message.content
```

**Step 5: 运行测试验证通过**

Run: `uv run pytest tests/test_summarizer.py -v`
Expected: PASS

**Step 6: Commit**

```bash
git add src/record_agent/summarizer/ tests/test_summarizer.py
git commit -m "feat: 添加总结生成模块"
```

---

## Task 6: API 模块 - OpenAI 兼容层

**Files:**
- Create: `src/record_agent/api/__init__.py`
- Create: `src/record_agent/api/openai_compat.py`
- Create: `src/record_agent/api/agent.py`
- Create: `tests/test_api_agent.py`

**Step 1: 创建测试文件**

```python
# tests/test_api_agent.py
import pytest
from record_agent.api.agent import RecordAgent, Intent
from datetime import date
import tempfile


def test_classify_intent_record():
    """测试意图识别 - 记录日志"""
    with tempfile.TemporaryDirectory() as tmpdir:
        agent = RecordAgent.__new__(RecordAgent)
        agent.logs_dir = tmpdir

        intent = agent.classify_intent("今天完成了设计文档")
        assert intent == Intent.RECORD


def test_classify_intent_weekly_summary():
    """测试意图识别 - 周报"""
    with tempfile.TemporaryDirectory() as tmpdir:
        agent = RecordAgent.__new__(RecordAgent)
        agent.logs_dir = tmpdir

        intent = agent.classify_intent("生成本周总结")
        assert intent == Intent.WEEKLY_SUMMARY


def test_classify_intent_monthly_summary():
    """测试意图识别 - 月报"""
    with tempfile.TemporaryDirectory() as tmpdir:
        agent = RecordAgent.__new__(RecordAgent)
        agent.logs_dir = tmpdir

        intent = agent.classify_intent("生成月报")
        assert intent == Intent.MONTHLY_SUMMARY


def test_classify_intent_query():
    """测试意图识别 - 查询"""
    with tempfile.TemporaryDirectory() as tmpdir:
        agent = RecordAgent.__new__(RecordAgent)
        agent.logs_dir = tmpdir

        intent = agent.classify_intent("上周做了什么？")
        assert intent == Intent.QUERY
```

**Step 2: 运行测试验证失败**

Run: `uv run pytest tests/test_api_agent.py -v`
Expected: FAIL - 模块不存在

**Step 3: 创建 api/__init__.py**

```python
# src/record_agent/api/__init__.py
"""API 模块"""

from .server import create_app
from .agent import RecordAgent, Intent

__all__ = ["create_app", "RecordAgent", "Intent"]
```

**Step 4: 创建 agent.py（意图识别和处理）**

```python
# src/record_agent/api/agent.py
"""日志智能体核心逻辑"""

from datetime import date, datetime
from enum import Enum
from typing import Optional
import re

from ..storage import LogReader, LogWriter
from ..summarizer import SummaryGenerator
from ..config import Config


class Intent(Enum):
    """用户意图"""
    RECORD = "record"               # 记录日志
    WEEKLY_SUMMARY = "weekly"       # 生成周报
    MONTHLY_SUMMARY = "monthly"     # 生成月报
    QUERY = "query"                 # 查询历史
    HELP = "help"                   # 帮助


class RecordAgent:
    """日志记录智能体"""

    RECORD_KEYWORDS = ["今天", "今日", "完成了", "做了", "完成", "记录"]
    WEEKLY_KEYWORDS = ["周报", "本周总结", "本周", "周总结"]
    MONTHLY_KEYWORDS = ["月报", "本月总结", "本月", "月总结"]
    QUERY_KEYWORDS = ["上周", "上周做了", "上个月", "查询", "查看", "有什么", "历史"]

    def __init__(self, config: Config):
        self.config = config
        self.logs_dir = config.storage.logs_dir
        self.reader = LogReader(self.logs_dir)
        self.writer = LogWriter(self.logs_dir)
        self.summarizer: Optional[SummaryGenerator] = None

        if config.llm.api_key:
            self.summarizer = SummaryGenerator(
                provider=config.llm.provider,
                model=config.llm.model,
                api_key=config.llm.api_key
            )

    def classify_intent(self, message: str) -> Intent:
        """识别用户意图"""
        message = message.lower().strip()

        # 周报
        if any(kw in message for kw in self.WEEKLY_KEYWORDS):
            return Intent.WEEKLY_SUMMARY

        # 月报
        if any(kw in message for kw in self.MONTHLY_KEYWORDS):
            return Intent.MONTHLY_SUMMARY

        # 查询
        if any(kw in message for kw in self.QUERY_KEYWORDS):
            return Intent.QUERY

        # 记录（默认）
        if any(kw in message for kw in self.RECORD_KEYWORDS):
            return Intent.RECORD

        # 短文本默认为记录
        if len(message) < 50:
            return Intent.RECORD

        return Intent.HELP

    def process(self, message: str) -> str:
        """处理用户消息"""
        intent = self.classify_intent(message)

        if intent == Intent.RECORD:
            return self._handle_record(message)
        elif intent == Intent.WEEKLY_SUMMARY:
            return self._handle_weekly_summary()
        elif intent == Intent.MONTHLY_SUMMARY:
            return self._handle_monthly_summary()
        elif intent == Intent.QUERY:
            return self._handle_query(message)
        else:
            return self._handle_help()

    def _handle_record(self, message: str) -> str:
        """处理记录日志"""
        today = date.today()
        self.writer.write_daily_log(today, message)
        weekday = ["周一", "周二", "周三", "周四", "周五", "周六", "周日"][today.weekday()]
        return f"已记录到 {today} {weekday} 的日志中。"

    def _handle_weekly_summary(self) -> str:
        """处理生成周报"""
        today = date.today()
        start, end = self.reader.get_week_bounds(today)
        logs = self.reader.read_date_range(start, end)

        if not logs:
            return f"本周 ({start} ~ {end}) 暂无日志记录。"

        if not self.summarizer:
            # 无 LLM，直接汇总
            return self._simple_weekly_summary(logs, start, end)

        try:
            summary = self.summarizer.generate_weekly_summary(logs, start, end)
            week_num = start.isocalendar()[1]
            name = f"{start.year}-W{week_num:02d}"
            self.writer.write_report("week", name, summary)
            return f"已生成本周周报:\n\n{summary}"
        except Exception as e:
            return f"生成周报失败: {e}"

    def _handle_monthly_summary(self) -> str:
        """处理生成月报"""
        today = date.today()
        start, end = self.reader.get_month_bounds(today)
        logs = self.reader.read_date_range(start, end)

        if not logs:
            return f"本月 ({start} ~ {end}) 暂无日志记录。"

        if not self.summarizer:
            return self._simple_monthly_summary(logs, start, end)

        try:
            summary = self.summarizer.generate_monthly_summary(logs, start, end)
            name = f"{start.year}-{start.month:02d}"
            self.writer.write_report("month", name, summary)
            return f"已生成本月月报:\n\n{summary}"
        except Exception as e:
            return f"生成月报失败: {e}"

    def _handle_query(self, message: str) -> str:
        """处理查询"""
        today = date.today()

        if "上周" in message:
            start, end = self.reader.get_week_bounds(today - __import__("datetime").timedelta(days=7))
            logs = self.reader.read_date_range(start, end)
            if not logs:
                return f"上周 ({start} ~ {end}) 暂无记录。"
            return self._format_query_result(logs, "上周")

        elif "上个月" in message:
            last_month = today.replace(day=1) - __import__("datetime").timedelta(days=1)
            start, end = self.reader.get_month_bounds(last_month)
            logs = self.reader.read_date_range(start, end)
            if not logs:
                return f"上个月 ({start} ~ {end}) 暂无记录。"
            return self._format_query_result(logs, "上个月")

        else:
            # 默认查询本周
            start, end = self.reader.get_week_bounds(today)
            logs = self.reader.read_date_range(start, end)
            if not logs:
                return f"本周 ({start} ~ {end}) 暂无记录。"
            return self._format_query_result(logs, "本周")

    def _format_query_result(self, logs: list, period: str) -> str:
        """格式化查询结果"""
        lines = [f"## {period}工作记录\n"]
        for d, content in logs:
            lines.append(f"### {d}\n")
            lines.append(content)
            lines.append("\n")
        return "\n".join(lines)

    def _simple_weekly_summary(self, logs: list, start: date, end: date) -> str:
        """简单周报（无 LLM）"""
        week_num = start.isocalendar()[1]
        lines = [
            f"# {start.year} 年第 {week_num} 周工作总结\n",
            f"> 时间范围: {start} ~ {end}\n",
            "## 本周记录\n",
        ]
        for d, content in logs:
            lines.append(f"### {d}\n\n{content}\n")
        lines.append(f"\n---\n*生成时间: {datetime.now().strftime('%Y-%m-%d %H:%M')}*")
        return "\n".join(lines)

    def _simple_monthly_summary(self, logs: list, start: date, end: date) -> str:
        """简单月报（无 LLM）"""
        lines = [
            f"# {start.year} 年 {start.month} 月工作总结\n",
            "## 本月记录\n",
        ]
        for d, content in logs:
            lines.append(f"### {d}\n\n{content}\n")
        lines.append(f"\n---\n*生成时间: {datetime.now().strftime('%Y-%m-%d %H:%M')}*")
        return "\n".join(lines)

    def _handle_help(self) -> str:
        """帮助信息"""
        return """工作日志智能体 - 使用说明

你可以：
1. 记录日志：直接告诉我今天做了什么
   例："今天完成了项目设计"

2. 生成周报：说"生成本周总结"

3. 生成月报：说"生成月报"

4. 查询历史：说"上周做了什么"或"查看上个月"

5. 获取帮助：说"帮助"
"""

**Step 5: 运行测试验证通过**

Run: `uv run pytest tests/test_api_agent.py -v`
Expected: PASS

**Step 6: Commit**

```bash
git add src/record_agent/api/agent.py tests/test_api_agent.py
git commit -m "feat: 添加智能体核心逻辑"
```

---

## Task 7: API Server

**Files:**
- Create: `src/record_agent/api/server.py`
- Create: `src/record_agent/api/openai_compat.py`
- Create: `tests/test_api_server.py`

**Step 1: 创建测试文件**

```python
# tests/test_api_server.py
import pytest
from fastapi.testclient import TestClient
from record_agent.api.server import create_app
from record_agent.config import Config
import tempfile


def test_chat_completions_record():
    """测试聊天接口 - 记录日志"""
    with tempfile.TemporaryDirectory() as tmpdir:
        config = Config()
        config.storage.logs_dir = tmpdir
        app = create_app(config)
        client = TestClient(app)

        response = client.post(
            "/v1/chat/completions",
            json={
                "model": "record-agent",
                "messages": [{"role": "user", "content": "今天完成了设计"}]
            }
        )

        assert response.status_code == 200
        data = response.json()
        assert "choices" in data
        assert len(data["choices"]) == 1
        assert "已记录" in data["choices"][0]["message"]["content"]


def test_list_models():
    """测试模型列表接口"""
    with tempfile.TemporaryDirectory() as tmpdir:
        config = Config()
        config.storage.logs_dir = tmpdir
        app = create_app(config)
        client = TestClient(app)

        response = client.get("/v1/models")

        assert response.status_code == 200
        data = response.json()
        assert "data" in data
        models = [m["id"] for m in data["data"]]
        assert "record-agent" in models
```

**Step 2: 运行测试验证失败**

Run: `uv run pytest tests/test_api_server.py -v`
Expected: FAIL - 模块不存在

**Step 3: 创建 server.py**

```python
# src/record_agent/api/server.py
"""FastAPI 服务器"""

from contextlib import asynccontextmanager
from typing import Optional
import uuid

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from ..config import Config
from .agent import RecordAgent


def create_app(config: Optional[Config] = None) -> FastAPI:
    """创建 FastAPI 应用"""
    if config is None:
        from ..config import load_config
        config = load_config()

    agent = RecordAgent(config)

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        # 启动时
        app.state.agent = agent
        app.state.config = config
        yield
        # 关闭时

    app = FastAPI(
        title="Record Agent",
        description="工作日志记录智能体",
        version="0.1.0",
        lifespan=lifespan
    )

    # CORS
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    # 注册路由
    from .openai_compat import router
    app.include_router(router, prefix="/v1")

    return app


# 默认应用实例
app = create_app()
```

**Step 4: 创建 openai_compat.py**

```python
# src/record_agent/api/openai_compat.py
"""OpenAI 兼容 API"""

from fastapi import APIRouter, Request
from fastapi.responses import StreamingResponse
from pydantic import BaseModel
from typing import Optional, List
import time
import uuid

router = APIRouter()


class Message(BaseModel):
    role: str
    content: str


class ChatRequest(BaseModel):
    model: str = "record-agent"
    messages: List[Message]
    stream: bool = False
    user: Optional[str] = None


class ChatResponse(BaseModel):
    id: str
    object: str = "chat.completion"
    created: int
    model: str
    choices: List[dict]
    usage: Optional[dict] = None


@router.post("/chat/completions")
async def chat_completions(request: Request, body: ChatRequest):
    """聊天补全接口"""
    agent = request.app.state.agent

    # 获取最后一条用户消息
    user_message = ""
    for msg in reversed(body.messages):
        if msg.role == "user":
            user_message = msg.content
            break

    if not user_message:
        user_message = "帮助"

    # 处理消息
    response_content = agent.process(user_message)

    if body.stream:
        # 流式响应
        async def generate():
            chunk_id = f"chatcmpl-{uuid.uuid4().hex[:8]}"
            created = int(time.time())

            # 发送内容
            for char in response_content:
                chunk = {
                    "id": chunk_id,
                    "object": "chat.completion.chunk",
                    "created": created,
                    "model": body.model,
                    "choices": [{
                        "index": 0,
                        "delta": {"content": char},
                        "finish_reason": None
                    }]
                }
                yield f"data: {chunk}\n\n"

            # 发送结束标记
            chunk = {
                "id": chunk_id,
                "object": "chat.completion.chunk",
                "created": created,
                "model": body.model,
                "choices": [{
                    "index": 0,
                    "delta": {},
                    "finish_reason": "stop"
                }]
            }
            yield f"data: {chunk}\n\n"
            yield "data: [DONE]\n\n"

        return StreamingResponse(
            generate(),
            media_type="text/event-stream"
        )

    # 非流式响应
    return ChatResponse(
        id=f"chatcmpl-{uuid.uuid4().hex[:8]}",
        created=int(time.time()),
        model=body.model,
        choices=[{
            "index": 0,
            "message": {
                "role": "assistant",
                "content": response_content
            },
            "finish_reason": "stop"
        }],
        usage={
            "prompt_tokens": len(user_message),
            "completion_tokens": len(response_content),
            "total_tokens": len(user_message) + len(response_content)
        }
    )


@router.get("/models")
async def list_models():
    """列出可用模型"""
    return {
        "object": "list",
        "data": [
            {
                "id": "record-agent",
                "object": "model",
                "created": 1700000000,
                "owned_by": "local"
            }
        ]
    }


@router.get("/models/{model_id}")
async def get_model(model_id: str):
    """获取模型信息"""
    if model_id != "record-agent":
        return {"error": "Model not found"}, 404

    return {
        "id": model_id,
        "object": "model",
        "created": 1700000000,
        "owned_by": "local"
    }
```

**Step 5: 运行测试验证通过**

Run: `uv run pytest tests/test_api_server.py -v`
Expected: PASS

**Step 6: Commit**

```bash
git add src/record_agent/api/server.py src/record_agent/api/openai_compat.py tests/test_api_server.py
git commit -m "feat: 添加 OpenAI 兼容 API"
```

---

## Task 8: 调度模块

**Files:**
- Create: `src/record_agent/scheduler/__init__.py`
- Create: `src/record_agent/scheduler/jobs.py`
- Create: `tests/test_scheduler.py`

**Step 1: 创建测试文件**

```python
# tests/test_scheduler.py
import pytest
from unittest.mock import Mock, patch
from record_agent.scheduler.jobs import Scheduler
from record_agent.config import Config, SchedulerConfig, SchedulerJobConfig
import tempfile


def test_scheduler_initialization():
    """测试调度器初始化"""
    with tempfile.TemporaryDirectory() as tmpdir:
        config = Config()
        config.storage.logs_dir = tmpdir
        config.scheduler = SchedulerConfig(
            enabled=True,
            jobs=[
                SchedulerJobConfig(name="周报", cron="0 20 * * 0", action="weekly_summary")
            ]
        )

        scheduler = Scheduler(config)
        assert scheduler.enabled == True
        assert len(scheduler.jobs) == 1
```

**Step 2: 运行测试验证失败**

Run: `uv run pytest tests/test_scheduler.py -v`
Expected: FAIL - 模块不存在

**Step 3: 创建 scheduler/__init__.py**

```python
# src/record_agent/scheduler/__init__.py
"""调度模块"""

from .jobs import Scheduler

__all__ = ["Scheduler"]
```

**Step 4: 创建 jobs.py**

```python
# src/record_agent/scheduler/jobs.py
"""定时任务调度"""

from datetime import date
from typing import Callable
from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.triggers.cron import CronTrigger

from ..config import Config
from ..storage import LogReader, LogWriter
from ..summarizer import SummaryGenerator


class Scheduler:
    """定时任务调度器"""

    def __init__(self, config: Config):
        self.config = config
        self.enabled = config.scheduler.enabled
        self.jobs = config.scheduler.jobs
        self.scheduler = BackgroundScheduler()
        self.reader = LogReader(config.storage.logs_dir)
        self.writer = LogWriter(config.storage.logs_dir)
        self.summarizer = None

        if config.llm.api_key:
            self.summarizer = SummaryGenerator(
                provider=config.llm.provider,
                model=config.llm.model,
                api_key=config.llm.api_key
            )

    def _generate_weekly_summary(self):
        """生成周报"""
        today = date.today()
        start, end = self.reader.get_week_bounds(today)
        logs = self.reader.read_date_range(start, end)

        if not logs:
            return

        if self.summarizer:
            try:
                summary = self.summarizer.generate_weekly_summary(logs, start, end)
            except Exception:
                # 失败时使用简单汇总
                summary = self._simple_summary(logs, start, end, "周")
        else:
            summary = self._simple_summary(logs, start, end, "周")

        week_num = start.isocalendar()[1]
        name = f"{start.year}-W{week_num:02d}"
        self.writer.write_report("week", name, summary)

    def _generate_monthly_summary(self):
        """生成月报"""
        today = date.today()
        start, end = self.reader.get_month_bounds(today)
        logs = self.reader.read_date_range(start, end)

        if not logs:
            return

        if self.summarizer:
            try:
                summary = self.summarizer.generate_monthly_summary(logs, start, end)
            except Exception:
                summary = self._simple_summary(logs, start, end, "月")
        else:
            summary = self._simple_summary(logs, start, end, "月")

        name = f"{start.year}-{start.month:02d}"
        self.writer.write_report("month", name, summary)

    def _simple_summary(self, logs, start, end, period_type):
        """简单汇总"""
        from datetime import datetime
        lines = [
            f"# {start.year} 年第 {start.isocalendar()[1] if period_type == '周' else start.month} {period_type}工作总结\n",
            f"> 时间范围: {start} ~ {end}\n" if period_type == "周" else "",
            "## 记录\n",
        ]
        for d, content in logs:
            lines.append(f"### {d}\n\n{content}\n")
        lines.append(f"\n---\n*生成时间: {datetime.now().strftime('%Y-%m-%d %H:%M')}*")
        return "\n".join(lines)

    def start(self):
        """启动调度器"""
        if not self.enabled:
            return

        action_map = {
            "weekly_summary": self._generate_weekly_summary,
            "monthly_summary": self._generate_monthly_summary,
        }

        for job in self.jobs:
            handler = action_map.get(job.action)
            if handler:
                self.scheduler.add_job(
                    handler,
                    CronTrigger.from_crontab(job.cron),
                    name=job.name
                )

        self.scheduler.start()

    def stop(self):
        """停止调度器"""
        self.scheduler.shutdown()
```

**Step 5: 运行测试验证通过**

Run: `uv run pytest tests/test_scheduler.py -v`
Expected: PASS

**Step 6: Commit**

```bash
git add src/record_agent/scheduler/ tests/test_scheduler.py
git commit -m "feat: 添加定时任务调度模块"
```

---

## Task 9: CLI 入口

**Files:**
- Create: `src/record_agent/main.py`
- Create: `tests/test_main.py`

**Step 1: 创建测试文件**

```python
# tests/test_main.py
import pytest
from click.testing import CliRunner
from record_agent.main import cli


def test_cli_help():
    """测试 CLI 帮助"""
    runner = CliRunner()
    result = runner.invoke(cli, ["--help"])
    assert result.exit_code == 0
    assert "record-agent" in result.output.lower() or "record" in result.output.lower()
```

**Step 2: 运行测试验证失败**

Run: `uv run pytest tests/test_main.py -v`
Expected: FAIL - 模块不存在

**Step 3: 添加 click 依赖**

在 `pyproject.toml` 中添加：
```toml
dependencies = [
    # ... 现有依赖
    "click>=8.1.0",
]
```

Run: `uv sync`

**Step 4: 创建 main.py**

```python
# src/record_agent/main.py
"""CLI 入口"""

import click
import uvicorn

from .config import load_config


@click.group()
@click.version_option()
def cli():
    """Record Agent - 工作日志记录智能体"""
    pass


@cli.command()
@click.option("--host", default=None, help="绑定地址")
@click.option("--port", default=None, type=int, help="端口号")
@click.option("--with-scheduler", is_flag=True, help="同时启动调度器")
def serve(host: str | None, port: int | None, with_scheduler: bool):
    """启动 API 服务"""
    config = load_config()

    host = host or config.server.host
    port = port or config.server.port

    if with_scheduler:
        from .scheduler import Scheduler
        scheduler = Scheduler(config)
        scheduler.start()
        click.echo(f"调度器已启动")

    click.echo(f"启动服务: http://{host}:{port}")
    uvicorn.run(
        "record_agent.api.server:app",
        host=host,
        port=port,
        reload=False
    )


@cli.command()
def scheduler():
    """启动调度器"""
    config = load_config()

    from .scheduler import Scheduler
    s = Scheduler(config)
    s.start()

    click.echo("调度器已启动，按 Ctrl+C 停止")
    try:
        import time
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        click.echo("\n调度器已停止")
        s.stop()


@cli.command()
@click.argument("content")
def record(content: str):
    """快速记录日志"""
    config = load_config()

    from .api.agent import RecordAgent
    agent = RecordAgent(config)
    result = agent.process(content)
    click.echo(result)


@cli.command()
@click.option("--type", "report_type", type=click.Choice(["week", "month"]), default="week", help="报告类型")
def report(report_type: str):
    """生成报告"""
    config = load_config()

    from .api.agent import RecordAgent
    agent = RecordAgent(config)

    if report_type == "week":
        result = agent.process("生成本周总结")
    else:
        result = agent.process("生成月报")

    click.echo(result)


def main():
    """入口函数"""
    cli()


if __name__ == "__main__":
    main()
```

**Step 5: 更新 pyproject.toml 脚本入口**

确保 `pyproject.toml` 中有：
```toml
[project.scripts]
record-agent = "record_agent.main:main"
```

**Step 6: 运行测试验证通过**

Run: `uv run pytest tests/test_main.py -v`
Expected: PASS

**Step 7: Commit**

```bash
git add src/record_agent/main.py tests/test_main.py pyproject.toml
git commit -m "feat: 添加 CLI 入口"
```

---

## Task 10: 集成测试与文档

**Files:**
- Create: `tests/test_integration.py`
- Create: `README.md`
- Create: `.gitignore`

**Step 1: 创建集成测试**

```python
# tests/test_integration.py
"""集成测试"""

import pytest
from fastapi.testclient import TestClient
from record_agent.api.server import create_app
from record_agent.config import Config
import tempfile
from datetime import date


def test_full_workflow():
    """测试完整工作流：记录 -> 查询 -> 生成周报"""
    with tempfile.TemporaryDirectory() as tmpdir:
        config = Config()
        config.storage.logs_dir = tmpdir
        app = create_app(config)
        client = TestClient(app)

        # 1. 记录日志
        response = client.post(
            "/v1/chat/completions",
            json={
                "model": "record-agent",
                "messages": [{"role": "user", "content": "今天完成了集成测试"}]
            }
        )
        assert response.status_code == 200
        assert "已记录" in response.json()["choices"][0]["message"]["content"]

        # 2. 查询本周
        response = client.post(
            "/v1/chat/completions",
            json={
                "model": "record-agent",
                "messages": [{"role": "user", "content": "本周做了什么"}]
            }
        )
        assert response.status_code == 200

        # 3. 生成周报
        response = client.post(
            "/v1/chat/completions",
            json={
                "model": "record-agent",
                "messages": [{"role": "user", "content": "生成本周总结"}]
            }
        )
        assert response.status_code == 200
```

**Step 2: 创建 README.md**

```markdown
# Record Agent

工作日志记录智能体，支持每日日志记录、周/月自动总结。

## 功能

- 每日日志记录（自由文本）
- 周报/月报自动生成
- OpenAI 兼容 API
- 定时任务调度

## 安装

\`\`\`bash
cd record
uv sync
\`\`\`

## 配置

复制环境变量示例：

\`\`\`bash
cp .env.example .env
# 编辑 .env 填入 OPENAI_API_KEY
\`\`\`

## 使用

### 启动服务

\`\`\`bash
# 启动 API 服务
uv run record-agent serve

# 同时启动调度器
uv run record-agent serve --with-scheduler

# 只启动调度器
uv run record-agent scheduler
\`\`\`

### CLI 快捷命令

\`\`\`bash
# 快速记录
uv run record-agent record "今天完成了设计"

# 生成报告
uv run record-agent report --type week
uv run record-agent report --type month
\`\`\`

### API 调用

\`\`\`python
from openai import OpenAI

client = OpenAI(base_url="http://localhost:8080/v1", api_key="dummy")

# 记录日志
response = client.chat.completions.create(
    model="record-agent",
    messages=[{"role": "user", "content": "今天完成了设计文档"}]
)

# 生成周报
response = client.chat.completions.create(
    model="record-agent",
    messages=[{"role": "user", "content": "生成本周总结"}]
)
\`\`\`

## 目录结构

\`\`\`
logs/
└── 2026/
    ├── 03-March/
    │   └── 2026-03-12.md
    ├── week-reports/
    │   └── 2026-W11.md
    └── month-reports/
        └── 2026-03.md
\`\`\`
```

**Step 3: 创建 .gitignore**

```
# Python
__pycache__/
*.py[cod]
.venv/
.env

# Logs
logs/

# IDE
.vscode/
.idea/

# Test
.pytest_cache/
.coverage
```

**Step 4: 运行所有测试**

Run: `uv run pytest -v`
Expected: 所有测试通过

**Step 5: Commit**

```bash
git add tests/test_integration.py README.md .gitignore
git commit -m "feat: 添加集成测试和文档"
```

---

## 完成检查清单

- [ ] 所有测试通过：`uv run pytest -v`
- [ ] 服务启动正常：`uv run record-agent serve`
- [ ] API 可访问：`curl http://localhost:8080/v1/models`
- [ ] 日志记录正常
- [ ] 周报/月报生成正常
