"""总结生成模块"""

from datetime import date, datetime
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
        """初始化总结生成器

        Args:
            provider: LLM 提供商，目前支持 openai
            model: 模型名称
            api_key: API 密钥
            base_url: API 基础 URL（可选）
        """
        self.provider = provider
        self.model = model
        self.client = OpenAI(api_key=api_key, base_url=base_url)

    def _format_logs(self, logs: list[tuple[date, str]]) -> str:
        """格式化日志用于总结

        Args:
            logs: 包含日期和内容的元组列表

        Returns:
            格式化后的日志字符串
        """
        parts = []
        for d, content in logs:
            parts.append(f"### {d}\n\n{content}")
        return "\n\n".join(parts)

    def _get_week_number(self, d: date) -> int:
        """获取周数

        Args:
            d: 日期

        Returns:
            ISO 周数
        """
        return d.isocalendar()[1]

    def generate_weekly_summary(
        self,
        logs: list[tuple[date, str]],
        start: date,
        end: date
    ) -> str:
        """生成周报

        Args:
            logs: 日志列表
            start: 开始日期
            end: 结束日期

        Returns:
            生成的周报内容
        """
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
        """生成月报

        Args:
            logs: 日志列表
            start: 开始日期
            end: 结束日期

        Returns:
            生成的月报内容
        """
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
