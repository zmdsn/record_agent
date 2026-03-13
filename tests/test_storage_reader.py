"""测试日志读取模块"""

import tempfile
from datetime import date
from pathlib import Path

import pytest

from record_agent.storage import LogWriter, LogReader


class TestLogReader:
    """LogReader 测试类"""

    def test_read_daily_log(self):
        """测试读取日志"""
        with tempfile.TemporaryDirectory() as tmpdir:
            writer = LogWriter(tmpdir)
            reader = LogReader(tmpdir)
            d = date(2026, 3, 12)
            content = "完成了存储模块的开发"

            # 写入日志
            writer.write_daily_log(d, content)

            # 读取日志
            result = reader.read_daily_log(d)

            assert result is not None
            assert content in result
            assert "# 2026-03-12" in result

    def test_read_nonexistent_log(self):
        """测试读取不存在的日志"""
        with tempfile.TemporaryDirectory() as tmpdir:
            reader = LogReader(tmpdir)
            d = date(2026, 3, 12)

            result = reader.read_daily_log(d)

            assert result is None

    def test_read_date_range(self):
        """测试读取日期范围"""
        with tempfile.TemporaryDirectory() as tmpdir:
            writer = LogWriter(tmpdir)
            reader = LogReader(tmpdir)

            # 写入多天的日志
            start = date(2026, 3, 10)
            end = date(2026, 3, 12)

            writer.write_daily_log(date(2026, 3, 10), "周一日志")
            writer.write_daily_log(date(2026, 3, 11), "周二日志")
            # 3月12日不写入，测试跳过不存在的日期

            logs = reader.read_date_range(start, end)

            assert len(logs) == 2
            assert logs[0][0] == date(2026, 3, 10)
            assert "周一日志" in logs[0][1]
            assert logs[1][0] == date(2026, 3, 11)
            assert "周二日志" in logs[1][1]

    def test_read_report(self):
        """测试读取周报/月报"""
        with tempfile.TemporaryDirectory() as tmpdir:
            writer = LogWriter(tmpdir)
            reader = LogReader(tmpdir)

            # 写入周报
            week_content = "# 周报\n\n本周工作总结"
            writer.write_report("week", "2026-W10", week_content)

            # 写入月报
            month_content = "# 月报\n\n本月工作总结"
            writer.write_report("month", "2026-03", month_content)

            # 读取周报
            result = reader.read_report("week", "2026-W10")
            assert result == week_content

            # 读取月报
            result = reader.read_report("month", "2026-03")
            assert result == month_content

            # 读取不存在的报告
            result = reader.read_report("week", "2026-W99")
            assert result is None

    def test_get_week_bounds(self):
        """测试获取周边界"""
        reader = LogReader("/tmp")

        # 2026-03-12 是周四，所在周应该是 3月9日(周一) 到 3月15日(周日)
        d = date(2026, 3, 12)
        start, end = reader.get_week_bounds(d)

        assert start == date(2026, 3, 9)
        assert end == date(2026, 3, 15)

        # 测试周一的情况
        monday = date(2026, 3, 9)
        start, end = reader.get_week_bounds(monday)
        assert start == date(2026, 3, 9)
        assert end == date(2026, 3, 15)

        # 测试周日的情况
        sunday = date(2026, 3, 15)
        start, end = reader.get_week_bounds(sunday)
        assert start == date(2026, 3, 9)
        assert end == date(2026, 3, 15)

    def test_get_month_bounds(self):
        """测试获取月边界"""
        reader = LogReader("/tmp")

        # 测试3月
        d = date(2026, 3, 15)
        start, end = reader.get_month_bounds(d)
        assert start == date(2026, 3, 1)
        assert end == date(2026, 3, 31)

        # 测试2月（非闰年）
        d = date(2026, 2, 15)
        start, end = reader.get_month_bounds(d)
        assert start == date(2026, 2, 1)
        assert end == date(2026, 2, 28)

        # 测试12月（跨年）
        d = date(2026, 12, 15)
        start, end = reader.get_month_bounds(d)
        assert start == date(2026, 12, 1)
        assert end == date(2026, 12, 31)

    def test_read_date_range_empty(self):
        """测试读取空的日期范围"""
        with tempfile.TemporaryDirectory() as tmpdir:
            reader = LogReader(tmpdir)

            # 没有写入任何日志
            logs = reader.read_date_range(date(2026, 3, 1), date(2026, 3, 7))

            assert logs == []
