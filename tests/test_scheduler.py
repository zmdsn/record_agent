"""调度模块测试"""

import tempfile
from pathlib import Path
from record_agent.config import Config, SchedulerConfig, SchedulerJobConfig, StorageConfig
from record_agent.scheduler import Scheduler


def test_scheduler_initialization():
    """测试调度器初始化"""
    with tempfile.TemporaryDirectory() as tmpdir:
        config = Config(
            storage=StorageConfig(logs_dir=tmpdir),
            scheduler=SchedulerConfig(
                enabled=True,
                jobs=[
                    SchedulerJobConfig(
                        name="周报",
                        cron="0 20 * * 0",
                        action="weekly_summary"
                    ),
                    SchedulerJobConfig(
                        name="月报",
                        cron="0 20 28 * *",
                        action="monthly_summary"
                    ),
                ]
            )
        )

        scheduler = Scheduler(config)

        assert scheduler.enabled == True
        assert len(scheduler.jobs) == 2
        assert scheduler.reader is not None
        assert scheduler.writer is not None
        assert scheduler.summarizer is None  # No API key


def test_scheduler_disabled():
    """测试调度器禁用"""
    config = Config(
        scheduler=SchedulerConfig(enabled=False, jobs=[])
    )

    scheduler = Scheduler(config)

    assert scheduler.enabled == False


def test_scheduler_simple_summary():
    """测试简单汇总功能"""
    with tempfile.TemporaryDirectory() as tmpdir:
        config = Config(
            storage=StorageConfig(logs_dir=tmpdir),
            scheduler=SchedulerConfig(enabled=False, jobs=[])
        )

        scheduler = Scheduler(config)

        from datetime import date
        logs = [
            (date(2026, 3, 10), "完成功能A"),
            (date(2026, 3, 11), "完成功能B"),
        ]
        start = date(2026, 3, 9)
        end = date(2026, 3, 15)

        summary = scheduler._simple_summary(logs, start, end, "周")

        assert "2026 年第" in summary
        assert "周工作总结" in summary
        assert "2026-03-10" in summary
        assert "2026-03-11" in summary
        assert "完成功能A" in summary
        assert "完成功能B" in summary


def test_scheduler_simple_summary_monthly():
    """测试月度简单汇总功能"""
    with tempfile.TemporaryDirectory() as tmpdir:
        config = Config(
            storage=StorageConfig(logs_dir=tmpdir),
            scheduler=SchedulerConfig(enabled=False, jobs=[])
        )

        scheduler = Scheduler(config)

        from datetime import date
        logs = [
            (date(2026, 3, 1), "月初工作"),
            (date(2026, 3, 15), "月中工作"),
        ]
        start = date(2026, 3, 1)
        end = date(2026, 3, 31)

        summary = scheduler._simple_summary(logs, start, end, "月")

        assert "2026 年第" in summary
        assert "月工作总结" in summary
        assert "月初工作" in summary
        assert "月中工作" in summary
