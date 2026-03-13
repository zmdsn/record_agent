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
        """写入每日日志

        如果日志文件已存在，内容将追加到现有内容中。
        如果是新文件，将创建带有标题和时间戳的日志文件。

        Args:
            d: 日期
            content: 日志内容

        Returns:
            写入的文件路径
        """
        path = self.get_log_path(d)
        self._ensure_dir(path)

        if path.exists():
            # 追加内容
            existing = path.read_text(encoding="utf-8")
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
        """写入周报或月报

        Args:
            report_type: 报告类型，"week" 或 "month"
            name: 报告名称，格式为 "{year}-{identifier}"，如 "2026-W11" 或 "2026-03"
            content: 报告内容

        Returns:
            写入的文件路径

        Raises:
            ValueError: 当 name 格式不正确时
        """
        # 验证 name 格式
        parts = name.split("-")
        if len(parts) != 2:
            raise ValueError(
                f"Invalid report name format: {name}. "
                f"Expected format: '{{year}}-{{identifier}}' (e.g., '2026-W11' or '2026-03')"
            )

        year = parts[0]
        if not year.isdigit() or len(year) != 4:
            raise ValueError(
                f"Invalid year in report name: {year}. "
                f"Expected 4-digit year."
            )

        dir_name = "week-reports" if report_type == "week" else "month-reports"
        path = self.logs_dir / year / dir_name / f"{name}.md"
        self._ensure_dir(path)
        path.write_text(content, encoding="utf-8")
        return path
