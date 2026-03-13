"""测试日志写入模块"""

import tempfile
from datetime import date
from pathlib import Path

import pytest

from record_agent.storage import LogWriter


class TestLogWriter:
    """LogWriter 测试类"""

    def test_get_log_path(self):
        """测试日志路径生成"""
        with tempfile.TemporaryDirectory() as tmpdir:
            writer = LogWriter(tmpdir)
            d = date(2026, 3, 12)
            path = writer.get_log_path(d)

            expected = Path(tmpdir) / "2026" / "03-March" / "2026-03-12.md"
            assert path == expected

    def test_write_daily_log_creates_file(self):
        """测试写入日志创建文件"""
        with tempfile.TemporaryDirectory() as tmpdir:
            writer = LogWriter(tmpdir)
            d = date(2026, 3, 12)
            content = "完成了存储模块的开发"

            path = writer.write_daily_log(d, content)

            assert path.exists()
            text = path.read_text(encoding="utf-8")
            assert "# 2026-03-12" in text
            assert "周四" in text
            assert "## 工作记录" in text
            assert content in text
            assert "---" in text
            assert "记录时间:" in text

    def test_append_daily_log(self):
        """测试追加日志内容"""
        with tempfile.TemporaryDirectory() as tmpdir:
            writer = LogWriter(tmpdir)
            d = date(2026, 3, 12)
            content1 = "上午完成了存储模块"
            content2 = "下午完成了测试"

            writer.write_daily_log(d, content1)
            path = writer.write_daily_log(d, content2)

            text = path.read_text(encoding="utf-8")
            assert content1 in text
            assert content2 in text
            # 确保只有一个标题
            assert text.count("# 2026-03-12") == 1

    def test_write_report(self):
        """测试写入周报/月报"""
        with tempfile.TemporaryDirectory() as tmpdir:
            writer = LogWriter(tmpdir)

            # 测试周报
            week_content = "# 周报\n\n本周工作总结"
            week_path = writer.write_report("week", "2026-W10", week_content)

            expected_week_path = Path(tmpdir) / "2026" / "week-reports" / "2026-W10.md"
            assert week_path == expected_week_path
            assert week_path.exists()
            assert week_path.read_text(encoding="utf-8") == week_content

            # 测试月报
            month_content = "# 月报\n\n本月工作总结"
            month_path = writer.write_report("month", "2026-03", month_content)

            expected_month_path = Path(tmpdir) / "2026" / "month-reports" / "2026-03.md"
            assert month_path == expected_month_path
            assert month_path.exists()
            assert month_path.read_text(encoding="utf-8") == month_content

    def test_month_names_mapping(self):
        """测试月份名称映射"""
        writer = LogWriter("/tmp")

        assert writer.MONTH_NAMES[1] == "January"
        assert writer.MONTH_NAMES[3] == "March"
        assert writer.MONTH_NAMES[12] == "December"

    def test_weekday_names(self):
        """测试星期名称"""
        writer = LogWriter("/tmp")

        # 2026-03-12 是周四
        d = date(2026, 3, 12)
        assert writer.WEEKDAY_NAMES[d.weekday()] == "周四"

    def test_log_path_different_months(self):
        """测试不同月份的日志路径"""
        with tempfile.TemporaryDirectory() as tmpdir:
            writer = LogWriter(tmpdir)

            jan = date(2026, 1, 15)
            dec = date(2026, 12, 25)

            jan_path = writer.get_log_path(jan)
            dec_path = writer.get_log_path(dec)

            assert "01-January" in str(jan_path)
            assert "12-December" in str(dec_path)

    def test_write_report_invalid_name_format(self):
        """测试无效的报告名称格式"""
        with tempfile.TemporaryDirectory() as tmpdir:
            writer = LogWriter(tmpdir)

            # 测试缺少分隔符
            with pytest.raises(ValueError, match="Invalid report name format"):
                writer.write_report("week", "invalid", "content")

            # 测试年份不是4位数字
            with pytest.raises(ValueError, match="Invalid year"):
                writer.write_report("week", "26-W11", "content")

    def test_write_report_empty_content(self):
        """测试空内容"""
        with tempfile.TemporaryDirectory() as tmpdir:
            writer = LogWriter(tmpdir)
            writer.write_report("week", "2026-W11", "")

            path = Path(tmpdir) / "2026" / "week-reports" / "2026-W11.md"
            assert path.exists()
            assert path.read_text(encoding="utf-8") == ""
