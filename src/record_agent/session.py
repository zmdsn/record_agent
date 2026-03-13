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
    started_at: datetime = field(default_factory=lambda: datetime.now())
    last_active: datetime = field(default_factory=lambda: datetime.now())

    def add_message(self, role: str, content: str) -> None:
        """添加消息

        Args:
            role: 角色 (user/assistant)
            content: 消息内容

        Raises:
            ValueError: 当 role 不是有效值时
        """
        if role not in ("user", "assistant"):
            raise ValueError(f"Invalid role: {role}. Must be 'user' or 'assistant'.")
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
