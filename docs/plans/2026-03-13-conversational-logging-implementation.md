# 对话式日志记录实现计划

> **For Claude:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**Goal:** 在 Record Agent 中实现对话式日志记录，用户可以通过多轮对话完善内容后再确认保存。

**Architecture:** 在 RecordAgent 中添加 Session 类和会话管理逻辑，扩展意图识别支持 CONFIRM/CANCEL/PREVIEW，修改 API 层支持 user 参数进行会话隔离。

**Tech Stack:** Python 3.12+, dataclasses, 现有 RecordAgent 架构

---

## Task 1: 创建 Session 类

**Files:**
- Create: `src/record_agent/session.py`
- Create: `tests/test_session.py`

**Step 1: 写测试**

```python
# tests/test_session.py
"""Session 类测试"""

import pytest
from datetime import datetime, timedelta
from record_agent.session import Session


def test_session_initialization():
    """测试会话初始化"""
    session = Session(user_id="test-user")
    assert session.user_id == "test-user"
    assert session.content == ""
    assert len(session.messages) == 0


def test_session_append_content():
    """测试追加内容"""
    session = Session(user_id="test")
    session.append_content("第一段")
    assert session.content == "第一段"

    session.append_content("第二段")
    assert session.content == "第一段\n第二段"


def test_session_add_message():
    """测试添加消息"""
    session = Session(user_id="test")
    session.add_message("user", "你好")
    session.add_message("assistant", "收到")

    assert len(session.messages) == 2
    assert session.messages[0] == {"role": "user", "content": "你好"}
    assert session.messages[1] == {"role": "assistant", "content": "收到"}


def test_session_is_expired():
    """测试超时检查"""
    session = Session(user_id="test")
    assert not session.is_expired(timeout_minutes=15)

    # 模拟超时
    session.last_active = datetime.now() - timedelta(minutes=20)
    assert session.is_expired(timeout_minutes=15)


def test_session_get_preview():
    """测试获取预览"""
    session = Session(user_id="test")
    assert session.get_preview() == "（暂无内容）"

    session.append_content("测试内容")
    assert session.get_preview() == "测试内容"
```

**Step 2: 运行测试验证失败**

Run: `uv run pytest tests/test_session.py -v`
Expected: FAIL - 模块不存在

**Step 3: 实现 Session 类**

```python
# src/record_agent/session.py
"""会话管理模块"""

from dataclasses import dataclass, field
from datetime import datetime, timedelta
from typing import Optional


@dataclass
class Session:
    """对话会话"""

    user_id: str
    content: str = ""
    messages: list[dict] = field(default_factory=list)
    started_at: datetime = field(default_factory=datetime.now)
    last_active: datetime = field(default_factory=datetime.now)

    def add_message(self, role: str, content: str) -> None:
        """添加消息

        Args:
            role: 角色 (user/assistant)
            content: 消息内容
        """
        self.messages.append({"role": role, "content": content})
        self.last_active = datetime.now()

    def append_content(self, new_content: str) -> None:
        """追加日志内容

        Args:
            new_content: 新内容
        """
        if self.content:
            self.content += "\n" + new_content
        else:
            self.content = new_content
        self.last_active = datetime.now()

    def is_expired(self, timeout_minutes: int = 15) -> bool:
        """检查是否超时

        Args:
            timeout_minutes: 超时分钟数

        Returns:
            是否已超时
        """
        elapsed = datetime.now() - self.last_active
        return elapsed.total_seconds() > timeout_minutes * 60

    def get_preview(self) -> str:
        """获取内容预览

        Returns:
            预览内容
        """
        return self.content or "（暂无内容）"
```

**Step 4: 运行测试验证通过**

Run: `uv run pytest tests/test_session.py -v`
Expected: PASS

**Step 5: Commit**

```bash
git add src/record_agent/session.py tests/test_session.py
git commit -m "feat: add Session class for conversational logging"
```

---

## Task 2: 扩展意图识别

**Files:**
- Modify: `src/record_agent/api/agent.py`
- Modify: `tests/test_api_agent.py`

**Step 1: 写测试**

```python
# 在 tests/test_api_agent.py 中添加

def test_classify_intent_confirm():
    """测试确认意图识别"""
    with tempfile.TemporaryDirectory() as tmpdir:
        config = Config()
        config.storage.logs_dir = tmpdir
        agent = RecordAgent(config)

        assert agent.classify_intent("确认") == Intent.CONFIRM
        assert agent.classify_intent("保存") == Intent.CONFIRM
        assert agent.classify_intent("好了") == Intent.CONFIRM
        assert agent.classify_intent("OK") == Intent.CONFIRM


def test_classify_intent_cancel():
    """测试取消意图识别"""
    with tempfile.TemporaryDirectory() as tmpdir:
        config = Config()
        config.storage.logs_dir = tmpdir
        agent = RecordAgent(config)

        assert agent.classify_intent("取消") == Intent.CANCEL
        assert agent.classify_intent("放弃") == Intent.CANCEL


def test_classify_intent_preview():
    """测试预览意图识别"""
    with tempfile.TemporaryDirectory() as tmpdir:
        config = Config()
        config.storage.logs_dir = tmpdir
        agent = RecordAgent(config)

        assert agent.classify_intent("预览") == Intent.PREVIEW
        assert agent.classify_intent("看看") == Intent.PREVIEW
```

**Step 2: 运行测试验证失败**

Run: `uv run pytest tests/test_api_agent.py::test_classify_intent_confirm -v`
Expected: FAIL - Intent.CONFIRM 不存在

**Step 3: 扩展 Intent 枚举和关键词**

在 `src/record_agent/api/agent.py` 中修改：

```python
class Intent(Enum):
    """用户意图"""
    RECORD = "record"
    CHAT = "chat"              # 对话模式
    CONFIRM = "confirm"        # 确认记录
    CANCEL = "cancel"          # 取消记录
    PREVIEW = "preview"        # 预览内容
    WEEKLY_SUMMARY = "weekly"
    MONTHLY_SUMMARY = "monthly"
    QUERY = "query"
    HELP = "help"


class RecordAgent:
    """日志记录智能体"""

    RECORD_KEYWORDS = ["今天", "今日", "完成了", "做了", "完成", "记录"]
    WEEKLY_KEYWORDS = ["周报", "本周总结", "本周", "周总结"]
    MONTHLY_KEYWORDS = ["月报", "本月总结", "本月", "月总结"]
    QUERY_KEYWORDS = ["上周", "上周做了", "上个月", "查询", "查看", "有什么", "历史"]
    CONFIRM_KEYWORDS = ["确认", "保存", "记录", "好了", "完成", "ok", "OK"]
    CANCEL_KEYWORDS = ["取消", "放弃", "不要了"]
    PREVIEW_KEYWORDS = ["预览", "看看", "显示"]
```

**Step 4: 修改 classify_intent 方法**

```python
def classify_intent(self, message: str) -> Intent:
    """识别用户意图"""
    message_lower = message.lower().strip()

    # 确认（优先级最高）
    if any(kw in message_lower for kw in self.CONFIRM_KEYWORDS):
        return Intent.CONFIRM

    # 取消
    if any(kw in message_lower for kw in self.CANCEL_KEYWORDS):
        return Intent.CANCEL

    # 预览
    if any(kw in message_lower for kw in self.PREVIEW_KEYWORDS):
        return Intent.PREVIEW

    # 周报
    if any(kw in message_lower for kw in self.WEEKLY_KEYWORDS):
        return Intent.WEEKLY_SUMMARY

    # 月报
    if any(kw in message_lower for kw in self.MONTHLY_KEYWORDS):
        return Intent.MONTHLY_SUMMARY

    # 查询
    if any(kw in message_lower for kw in self.QUERY_KEYWORDS):
        return Intent.QUERY

    # 记录或对话
    if any(kw in message_lower for kw in self.RECORD_KEYWORDS):
        return Intent.CHAT

    # 短文本默认为对话
    if len(message) < 100:
        return Intent.CHAT

    return Intent.HELP
```

**Step 5: 运行测试验证通过**

Run: `uv run pytest tests/test_api_agent.py -v`
Expected: PASS

**Step 6: Commit**

```bash
git add src/record_agent/api/agent.py tests/test_api_agent.py
git commit -m "feat: extend Intent enum with CONFIRM, CANCEL, PREVIEW"
```

---

## Task 3: 实现会话管理

**Files:**
- Modify: `src/record_agent/api/agent.py`
- Modify: `tests/test_api_agent.py`

**Step 1: 写测试**

```python
# 在 tests/test_api_agent.py 中添加

def test_start_session():
    """测试开始会话"""
    with tempfile.TemporaryDirectory() as tmpdir:
        config = Config()
        config.storage.logs_dir = tmpdir
        agent = RecordAgent(config)

        result = agent.process("今天完成了项目设计", user_id="test-user")

        assert "test-user" in agent.sessions
        assert "预览" in result or "补充" in result


def test_continue_session():
    """测试继续会话"""
    with tempfile.TemporaryDirectory() as tmpdir:
        config = Config()
        config.storage.logs_dir = tmpdir
        agent = RecordAgent(config)

        # 开始会话
        agent.process("今天完成了项目设计", user_id="test-user")

        # 继续会话
        result = agent.process("花了大约2小时", user_id="test-user")

        session = agent.sessions["test-user"]
        assert "项目设计" in session.content
        assert "2小时" in session.content


def test_confirm_session():
    """测试确认保存"""
    with tempfile.TemporaryDirectory() as tmpdir:
        config = Config()
        config.storage.logs_dir = tmpdir
        agent = RecordAgent(config)

        # 开始会话
        agent.process("测试内容", user_id="test-user")

        # 确认
        result = agent.process("确认", user_id="test-user")

        assert "已记录" in result
        assert "test-user" not in agent.sessions


def test_cancel_session():
    """测试取消会话"""
    with tempfile.TemporaryDirectory() as tmpdir:
        config = Config()
        config.storage.logs_dir = tmpdir
        agent = RecordAgent(config)

        # 开始会话
        agent.process("测试内容", user_id="test-user")

        # 取消
        result = agent.process("取消", user_id="test-user")

        assert "取消" in result or "未保存" in result
        assert "test-user" not in agent.sessions
```

**Step 2: 运行测试验证失败**

Run: `uv run pytest tests/test_api_agent.py::test_start_session -v`
Expected: FAIL - sessions 属性不存在

**Step 3: 添加会话管理到 RecordAgent**

在 `src/record_agent/api/agent.py` 中：

```python
# 顶部添加导入
from ..session import Session

# 在 RecordAgent.__init__ 中添加
self.sessions: dict[str, Session] = {}
```

**Step 4: 修改 process 方法**

```python
def process(self, message: str, user_id: str = "default") -> str:
    """处理用户消息

    Args:
        message: 用户消息
        user_id: 用户标识

    Returns:
        响应内容
    """
    intent = self.classify_intent(message)
    session = self._get_active_session(user_id)

    # 确认保存
    if intent == Intent.CONFIRM:
        return self._confirm_session(user_id)

    # 取消
    if intent == Intent.CANCEL:
        return self._cancel_session(user_id)

    # 预览
    if intent == Intent.PREVIEW:
        return self._get_preview(user_id)

    # 有活跃会话，继续对话
    if session:
        return self._continue_session(user_id, message)

    # 创建新会话
    if intent in (Intent.RECORD, Intent.CHAT):
        return self._start_session(user_id, message)

    # 其他意图
    if intent == Intent.WEEKLY_SUMMARY:
        return self._handle_weekly_summary()
    elif intent == Intent.MONTHLY_SUMMARY:
        return self._handle_monthly_summary()
    elif intent == Intent.QUERY:
        return self._handle_query(message)
    else:
        return self._handle_help()
```

**Step 5: 实现会话管理方法**

```python
def _get_active_session(self, user_id: str) -> Optional[Session]:
    """获取活跃会话"""
    session = self.sessions.get(user_id)
    if session and session.is_expired(timeout_minutes=15):
        self._auto_save_session(user_id)
        return None
    return session

def _start_session(self, user_id: str, message: str) -> str:
    """开始新会话"""
    session = Session(user_id=user_id)
    session.append_content(message)
    session.add_message("user", message)
    self.sessions[user_id] = session

    response = self._ai_respond(session)
    session.add_message("assistant", response)

    return f"{response}\n\n--- 当前内容预览 ---\n{session.get_preview()}"

def _continue_session(self, user_id: str, message: str) -> str:
    """继续会话"""
    session = self.sessions[user_id]
    session.append_content(message)
    session.add_message("user", message)

    response = self._ai_respond(session)
    session.add_message("assistant", response)

    if self._should_ask_confirm(session):
        return f"{response}\n\n📝 内容已较完整，说「确认」保存，或继续补充。"

    return f"{response}\n\n--- 当前内容预览 ---\n{session.get_preview()}"

def _confirm_session(self, user_id: str) -> str:
    """确认保存"""
    session = self.sessions.get(user_id)
    if not session:
        return "没有正在进行的对话。"

    if not session.content.strip():
        return "内容为空，无法保存。"

    today = date.today()
    self.writer.write_daily_log(today, session.content)
    del self.sessions[user_id]

    weekday = ["周一", "周二", "周三", "周四", "周五", "周六", "周日"][today.weekday()]
    return f"✅ 已记录到 {today} {weekday} 的日志中。"

def _cancel_session(self, user_id: str) -> str:
    """取消会话"""
    if user_id in self.sessions:
        del self.sessions[user_id]
        return "已取消，内容未保存。"
    return "没有正在进行的对话。"

def _get_preview(self, user_id: str) -> str:
    """获取预览"""
    session = self.sessions.get(user_id)
    if not session:
        return "没有正在进行的对话。"
    return f"--- 当前内容预览 ---\n{session.get_preview()}"

def _auto_save_session(self, user_id: str) -> None:
    """超时自动保存"""
    session = self.sessions.get(user_id)
    if session and session.content.strip():
        today = date.today()
        self.writer.write_daily_log(today, session.content)
    if user_id in self.sessions:
        del self.sessions[user_id]
```

**Step 6: 实现 AI 回复方法**

```python
def _ai_respond(self, session: Session) -> str:
    """AI 生成回复"""
    if not self.summarizer:
        return self._simple_respond(session)

    prompt = f"""你是一个工作日志助手。用户正在记录今天的工作内容。

当前已收集的内容：
{session.content}

请根据用户的输入：
1. 如果内容简单，追问更多细节（如耗时、成果、困难等）
2. 如果内容已完整，帮助润色整理
3. 回复简洁，不超过 100 字

用户的最新输入：{session.messages[-1]["content"] if session.messages else ""}

请直接回复："""

    try:
        response = self.summarizer.client.chat.completions.create(
            model=self.config.llm.model,
            messages=[{"role": "user", "content": prompt}]
        )
        return response.choices[0].message.content
    except Exception:
        return self._simple_respond(session)

def _simple_respond(self, session: Session) -> str:
    """无 LLM 时的简单回复"""
    if len(session.content) < 50:
        return "收到。还有其他要补充的吗？比如耗时、遇到的困难、成果等。"
    return "内容已记录。说「确认」保存，或继续补充。"

def _should_ask_confirm(self, session: Session) -> bool:
    """判断是否应该询问确认"""
    # 内容足够长时询问
    if len(session.content) > 100:
        return True
    # 对话轮数足够时询问
    if len(session.messages) >= 6:
        return True
    return False
```

**Step 7: 运行测试验证通过**

Run: `uv run pytest tests/test_api_agent.py -v`
Expected: PASS

**Step 8: Commit**

```bash
git add src/record_agent/api/agent.py tests/test_api_agent.py
git commit -m "feat: implement session management for conversational logging"
```

---

## Task 4: 更新 API 层支持 user 参数

**Files:**
- Modify: `src/record_agent/api/openai_compat.py`
- Modify: `tests/test_api_server.py`

**Step 1: 写测试**

```python
# 在 tests/test_api_server.py 中添加

def test_chat_with_user_param():
    """测试 user 参数隔离会话"""
    with tempfile.TemporaryDirectory() as tmpdir:
        config = Config()
        config.storage.logs_dir = tmpdir
        app = create_app(config)
        client = TestClient(app)

        # 用户 A 开始会话
        response = client.post(
            "/v1/chat/completions",
            json={
                "model": "record-agent",
                "messages": [{"role": "user", "content": "用户A的内容"}],
                "user": "user-a"
            }
        )
        assert response.status_code == 200

        # 用户 B 开始会话
        response = client.post(
            "/v1/chat/completions",
            json={
                "model": "record-agent",
                "messages": [{"role": "user", "content": "用户B的内容"}],
                "user": "user-b"
            }
        )
        assert response.status_code == 200

        # 用户 A 继续会话
        response = client.post(
            "/v1/chat/completions",
            json={
                "model": "record-agent",
                "messages": [{"role": "user", "content": "继续A"}],
                "user": "user-a"
            }
        )
        assert response.status_code == 200
```

**Step 2: 运行测试验证失败**

Run: `uv run pytest tests/test_api_server.py::test_chat_with_user_param -v`
Expected: FAIL - user 参数未使用

**Step 3: 修改 openai_compat.py**

```python
# 在 chat_completions 函数中修改
@router.post("/chat/completions")
async def chat_completions(request: Request, body: ChatRequest):
    """聊天补全接口"""
    agent = request.app.state.agent

    user_message = ""
    for msg in reversed(body.messages):
        if msg.role == "user":
            user_message = msg.content
            break

    if not user_message:
        user_message = "帮助"

    # 使用 user 参数作为会话标识
    user_id = body.user or "default"
    response_content = agent.process(user_message, user_id=user_id)

    # ... 其余代码不变
```

**Step 4: 运行测试验证通过**

Run: `uv run pytest tests/test_api_server.py -v`
Expected: PASS

**Step 5: Commit**

```bash
git add src/record_agent/api/openai_compat.py tests/test_api_server.py
git commit -m "feat: support user parameter for session isolation"
```

---

## Task 5: 更新 __init__.py 导出

**Files:**
- Modify: `src/record_agent/__init__.py`

**Step 1: 更新导出**

```python
# src/record_agent/__init__.py
"""Record Agent - 工作日志记录智能体"""

__version__ = "0.1.0"

from .session import Session
from .config import Config, load_config

__all__ = ["__version__", "Session", "Config", "load_config"]
```

**Step 2: Commit**

```bash
git add src/record_agent/__init__.py
git commit -m "feat: export Session class"
```

---

## Task 6: 集成测试

**Files:**
- Modify: `tests/test_integration.py`

**Step 1: 添加对话流程测试**

```python
# 在 tests/test_integration.py 中添加

def test_conversational_logging_workflow():
    """测试对话式记录完整流程"""
    with tempfile.TemporaryDirectory() as tmpdir:
        config = Config()
        config.storage.logs_dir = tmpdir
        app = create_app(config)
        client = TestClient(app)

        # 1. 开始对话
        response = client.post(
            "/v1/chat/completions",
            json={
                "model": "record-agent",
                "messages": [{"role": "user", "content": "今天完成了对话式日志功能"}]
            }
        )
        assert response.status_code == 200
        assert "预览" in response.json()["choices"][0]["message"]["content"]

        # 2. 继续补充
        response = client.post(
            "/v1/chat/completions",
            json={
                "model": "record-agent",
                "messages": [{"role": "user", "content": "花了3小时，遇到一些技术难点"}]
            }
        )
        assert response.status_code == 200

        # 3. 确认保存
        response = client.post(
            "/v1/chat/completions",
            json={
                "model": "record-agent",
                "messages": [{"role": "user", "content": "确认"}]
            }
        )
        assert response.status_code == 200
        content = response.json()["choices"][0]["message"]["content"]
        assert "已记录" in content
```

**Step 2: 运行所有测试**

Run: `uv run pytest -v`
Expected: 所有测试通过

**Step 3: Commit**

```bash
git add tests/test_integration.py
git commit -m "test: add conversational logging integration test"
```

---

## 完成检查清单

- [ ] 所有测试通过：`uv run pytest -v`
- [ ] 服务启动正常：`uv run record-agent serve`
- [ ] 对话模式正常工作
- [ ] 确认/取消功能正常
- [ ] 多用户会话隔离正常
