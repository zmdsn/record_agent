"""定时任务调度"""

from datetime import date, datetime
from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.triggers.cron import CronTrigger

from ..config import Config
from ..storage import LogReader, LogWriter
from ..summarizer import SummaryGenerator


class Scheduler:
    """定时任务调度器"""

    def __init__(self, config: Config):
        """初始化调度器

        Args:
            config: 配置对象
        """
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

    def _simple_summary(self, logs, start: date, end: date, period_type: str) -> str:
        """简单汇总（无 LLM）

        Args:
            logs: 日志列表
            start: 开始日期
            end: 结束日期
            period_type: 周期类型（"周" 或 "月"）

        Returns:
            汇总内容
        """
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
