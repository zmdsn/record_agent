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
        """读取指定日期的日志

        Args:
            d: 日期

        Returns:
            日志内容，如果不存在返回 None
        """
        path = self.writer.get_log_path(d)
        if path.exists():
            return path.read_text(encoding="utf-8")
        return None

    def read_date_range(self, start: date, end: date) -> list[tuple[date, str]]:
        """读取日期范围内的所有日志

        Args:
            start: 开始日期
            end: 结束日期

        Returns:
            包含日期和内容的元组列表
        """
        logs = []
        current = start
        while current <= end:
            content = self.read_daily_log(current)
            if content:
                logs.append((current, content))
            current += timedelta(days=1)
        return logs

    def read_report(self, report_type: str, name: str) -> Optional[str]:
        """读取周报或月报

        Args:
            report_type: "week" 或 "month"
            name: 报告名称，如 "2026-W11" 或 "2026-03"

        Returns:
            报告内容，如果不存在返回 None
        """
        dir_name = "week-reports" if report_type == "week" else "month-reports"
        year = name.split("-")[0]
        path = self.logs_dir / year / dir_name / f"{name}.md"
        if path.exists():
            return path.read_text(encoding="utf-8")
        return None

    def get_week_bounds(self, d: date) -> tuple[date, date]:
        """获取指定日期所在周的起止日期（周一到周日）

        Args:
            d: 日期

        Returns:
            (周一日期, 周日日期)
        """
        start = d - timedelta(days=d.weekday())
        end = start + timedelta(days=6)
        return start, end

    def get_month_bounds(self, d: date) -> tuple[date, date]:
        """获取指定日期所在月的起止日期

        Args:
            d: 日期

        Returns:
            (月初日期, 月末日期)
        """
        start = d.replace(day=1)
        if d.month == 12:
            next_month = d.replace(year=d.year + 1, month=1, day=1)
        else:
            next_month = d.replace(month=d.month + 1, day=1)
        end = next_month - timedelta(days=1)
        return start, end
