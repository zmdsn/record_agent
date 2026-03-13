# 对话式日志记录设计文档

> 创建日期: 2026-03-13

## 概述

在记录日志之前，通过多轮对话帮助用户梳理、补充细节、润色内容，然后再保存。

## 需求总结

| 项目 | 选择 |
|------|------|
| 对话目的 | 混合模式（梳理、补充细节、润色） |
| 触发方式 | 默认开启 |
| 结束方式 | 关键词确认 + 超时(15分钟) + 智能判断 |
| 轮数限制 | 无限制 |
| 内容呈现 | 实时预览 |

## 整体架构

```
RecordAgent
├── sessions: dict[str, Session]     # 用户会话字典
├── create_session(user_id)          # 创建会话
├── get_session(user_id)             # 获取会话
├── process_with_session(user_id, message)  # 带会话的处理
└── Session
    ├── content: str                 # 累积的内容
    ├── messages: list               # 对话历史
    ├── started_at: datetime         # 开始时间
    └── last_active: datetime        # 最后活跃时间
```

## 意图识别扩展

新增意图类型：

```python
class Intent(Enum):
    RECORD = "record"
    CHAT = "chat"              # 新增：对话模式
    CONFIRM = "confirm"        # 新增：确认记录
    CANCEL = "cancel"          # 新增：取消记录
    PREVIEW = "preview"        # 新增：预览内容
    WEEKLY_SUMMARY = "weekly"
    MONTHLY_SUMMARY = "monthly"
    QUERY = "query"
    HELP = "help"
```

关键词映射：

```python
CONFIRM_KEYWORDS = ["确认", "保存", "记录", "好了", "完成", "ok", "OK"]
CANCEL_KEYWORDS = ["取消", "放弃", "不要了"]
PREVIEW_KEYWORDS = ["预览", "看看", "显示"]
```

## 会话处理流程

```python
def process(self, message: str, user_id: str = "default") -> str:
    """处理用户消息"""

    # 1. 识别意图
    intent = self.classify_intent(message)

    # 2. 检查是否有活跃会话
    session = self.get_active_session(user_id)

    # 3. 处理逻辑
    if intent == Intent.CONFIRM:
        return self._confirm_session(user_id)

    elif intent == Intent.CANCEL:
        return self._cancel_session(user_id)

    elif intent == Intent.PREVIEW:
        return self._get_preview(user_id)

    elif session:
        # 有活跃会话，追加内容
        return self._continue_session(user_id, message)

    elif intent == Intent.RECORD or intent == Intent.CHAT:
        # 创建新会话
        return self._start_session(user_id, message)

    else:
        # 其他意图正常处理
        return self._handle_other_intent(intent, message)
```

## Session 类设计

```python
@dataclass
class Session:
    """对话会话"""
    user_id: str
    content: str = ""                    # 累积的日志内容
    messages: list[dict] = field(default_factory=list)  # 对话历史
    started_at: datetime = field(default_factory=datetime.now)
    last_active: datetime = field(default_factory=datetime.now)

    def add_message(self, role: str, content: str):
        """添加消息"""
        self.messages.append({"role": role, "content": content})
        self.last_active = datetime.now()

    def append_content(self, new_content: str):
        """追加日志内容"""
        if self.content:
            self.content += "\n" + new_content
        else:
            self.content = new_content

    def is_expired(self, timeout_minutes: int = 15) -> bool:
        """检查是否超时"""
        elapsed = datetime.now() - self.last_active
        return elapsed.total_seconds() > timeout_minutes * 60

    def get_preview(self) -> str:
        """获取预览"""
        return self.content or "（暂无内容）"
```

## AI 对话处理

```python
def _start_session(self, user_id: str, message: str) -> str:
    """开始新会话"""
    session = Session(user_id=user_id)
    session.append_content(message)
    session.add_message("user", message)
    self.sessions[user_id] = session

    # AI 回复，可能追问或润色
    response = self._ai_respond(session)
    session.add_message("assistant", response)

    return f"{response}\n\n--- 当前内容预览 ---\n{session.get_preview()}"

def _continue_session(self, user_id: str, message: str) -> str:
    """继续会话"""
    session = self.sessions[user_id]
    session.append_content(message)
    session.add_message("user", message)

    # AI 回复
    response = self._ai_respond(session)
    session.add_message("assistant", response)

    # 智能判断：内容足够完整时询问确认
    if self._should_ask_confirm(session):
        return f"{response}\n\n📝 内容已较完整，说「确认」保存，或继续补充。"

    return f"{response}\n\n--- 当前内容预览 ---\n{session.get_preview()}"
```

## AI 回复逻辑

```python
def _ai_respond(self, session: Session) -> str:
    """AI 生成回复"""

    if not self.summarizer:
        # 无 LLM 时简单回复
        return self._simple_respond(session)

    # 构建对话提示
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
```

## 确认与取消逻辑

```python
def _confirm_session(self, user_id: str) -> str:
    """确认记录"""
    session = self.sessions.get(user_id)
    if not session:
        return "没有正在进行的对话。"

    if not session.content.strip():
        return "内容为空，无法保存。"

    # 保存日志
    today = date.today()
    self.writer.write_daily_log(today, session.content)

    # 清理会话
    del self.sessions[user_id]

    weekday = ["周一", "周二", "周三", "周四", "周五", "周六", "周日"][today.weekday()]
    return f"✅ 已记录到 {today} {weekday} 的日志中。"

def _cancel_session(self, user_id: str) -> str:
    """取消记录"""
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
```

## 超时处理

```python
def get_active_session(self, user_id: str) -> Optional[Session]:
    """获取活跃会话，超时则自动保存"""
    session = self.sessions.get(user_id)

    if session and session.is_expired(timeout_minutes=15):
        # 超时自动保存
        self._auto_save_session(user_id)
        return None

    return session

def _auto_save_session(self, user_id: str) -> str:
    """超时自动保存"""
    session = self.sessions.get(user_id)
    if not session or not session.content.strip():
        return ""

    today = date.today()
    self.writer.write_daily_log(today, session.content)
    del self.sessions[user_id]

    return session.content
```

## API 层修改

`openai_compat.py` 需要支持 `user` 参数来区分不同用户：

```python
class ChatRequest(BaseModel):
    model: str = "record-agent"
    messages: List[Message]
    stream: bool = False
    user: Optional[str] = None  # 用户标识，用于会话隔离
```

在处理请求时传递 `user_id`：

```python
user_id = body.user or "default"
response_content = agent.process(user_message, user_id=user_id)
```
