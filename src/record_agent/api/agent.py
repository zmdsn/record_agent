"""日志智能体核心逻辑"""

from datetime import date, datetime, timedelta
from enum import Enum
from typing import Optional
import re

from ..storage import LogReader, LogWriter
from ..summarizer import SummaryGenerator
from ..config import Config
from ..session import Session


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
    CONFIRM_KEYWORDS = ["确认", "保存", "好了", "ok", "OK"]
    CANCEL_KEYWORDS = ["取消", "放弃", "不要了"]
    PREVIEW_KEYWORDS = ["预览", "看看", "显示"]

    # 启发性对话系统提示
    COACH_SYSTEM_PROMPT = """你是一个工作日志助手，也是一个职业成长教练。

你的角色：
- 帮助用户记录工作内容
- 通过启发性问题帮助用户反思和成长
- 关注用户的状态和情绪

## 交流风格

根据内容选择方向：
- 完成任务 → 问收获、学到了什么
- 遇到困难 → 问如何解决、需要什么支持
- 日常记录 → 问感受、最有价值的部分
- 目标相关 → 问如何推进长期目标

## 问题强度（根据对话轮数）

第 1-2 轮：轻度问题
- "今天最有成就感的事是什么？"
- "这件事让你有什么感受？"

第 3-4 轮：中度问题
- "这件事对你接下来的工作有什么启发？"
- "如果重来一次，你会怎么做？"

第 5+ 轮：深度问题
- "这件事对你长期目标的意义是什么？"
- "你希望一年后的自己如何看今天的工作？"

## 重要规则

1. **不要每次都问启发性问题** - 约 40% 的时候简单确认即可
2. **问题简洁** - 不超过 50 字
3. **语气自然** - 像朋友聊天，不要说教
4. **如果内容已经很完整** - 直接提示确认保存

## 回复格式

直接回复，不要加任何前缀或标记。"""

    def __init__(self, config: Config):
        """初始化智能体

        Args:
            config: 配置对象
        """
        self.config = config
        self.logs_dir = config.storage.logs_dir
        self.reader = LogReader(self.logs_dir)
        self.writer = LogWriter(self.logs_dir)
        self.summarizer: Optional[SummaryGenerator] = None
        self.sessions: dict[str, Session] = {}

        if config.llm.api_key:
            self.summarizer = SummaryGenerator(
                provider=config.llm.provider,
                model=config.llm.model,
                api_key=config.llm.api_key
            )

    def classify_intent(self, message: str) -> Intent:
        """识别用户意图

        Args:
            message: 用户消息

        Returns:
            识别出的意图
        """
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

        if any(kw in message for kw in self.WEEKLY_KEYWORDS):
            return Intent.WEEKLY_SUMMARY

        if any(kw in message for kw in self.MONTHLY_KEYWORDS):
            return Intent.MONTHLY_SUMMARY

        if any(kw in message for kw in self.QUERY_KEYWORDS):
            return Intent.QUERY

        if any(kw in message for kw in self.RECORD_KEYWORDS):
            return Intent.RECORD

        if len(message) < 50:
            return Intent.CHAT

        return Intent.HELP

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

        if intent == Intent.CONFIRM:
            return self._confirm_session(user_id)

        if intent == Intent.CANCEL:
            return self._cancel_session(user_id)

        if intent == Intent.PREVIEW:
            return self._get_preview(user_id)

        if session:
            return self._continue_session(user_id, message)

        if intent in (Intent.RECORD, Intent.CHAT):
            return self._start_session(user_id, message)

        if intent == Intent.WEEKLY_SUMMARY:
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

    def _get_active_session(self, user_id: str) -> Optional[Session]:
        """获取活跃会话，超时则自动保存"""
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
        """确认记录"""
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

    def _auto_save_session(self, user_id: str) -> None:
        """超时自动保存"""
        session = self.sessions.get(user_id)
        if session and session.content.strip():
            today = date.today()
            self.writer.write_daily_log(today, session.content)
        if user_id in self.sessions:
            del self.sessions[user_id]

    def _ai_respond(self, session: Session) -> str:
        """AI 生成回复"""
        if not self.summarizer:
            return self._simple_respond(session)

        # 计算对话轮数
        round_num = len([m for m in session.messages if m["role"] == "user"])
        user_input = session.messages[-1]["content"] if session.messages else ""

        user_prompt = f"""当前已收集的内容：
{session.content}

对话轮数：第 {round_num} 轮
用户的最新输入：{user_input}

请回复："""

        try:
            response = self.summarizer.client.chat.completions.create(
                model=self.config.llm.model,
                messages=[
                    {"role": "system", "content": self.COACH_SYSTEM_PROMPT},
                    {"role": "user", "content": user_prompt}
                ]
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
        if len(session.content) > 100:
            return True
        if len(session.messages) >= 6:
            return True
        return False

    def _handle_weekly_summary(self) -> str:
        """处理生成周报"""
        today = date.today()
        start, end = self.reader.get_week_bounds(today)
        logs = self.reader.read_date_range(start, end)

        if not logs:
            return f"本周 ({start} ~ {end}) 暂无日志记录。"

        if not self.summarizer:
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
            start, end = self.reader.get_week_bounds(today - timedelta(days=7))
            logs = self.reader.read_date_range(start, end)
            if not logs:
                return f"上周 ({start} ~ {end}) 暂无记录。"
            return self._format_query_result(logs, "上周")

        elif "上个月" in message:
            last_month = today.replace(day=1) - timedelta(days=1)
            start, end = self.reader.get_month_bounds(last_month)
            logs = self.reader.read_date_range(start, end)
            if not logs:
                return f"上个月 ({start} ~ {end}) 暂无记录。"
            return self._format_query_result(logs, "上个月")

        else:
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
