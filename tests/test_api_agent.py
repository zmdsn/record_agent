"""测试智能体核心模块"""

import tempfile
from datetime import date
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest

from record_agent.api import RecordAgent, Intent
from record_agent.config import Config, StorageConfig, LLMConfig


class TestIntentClassification:
    """意图识别测试类"""

    @pytest.fixture
    def agent(self):
        """创建测试用的 agent 实例"""
        with tempfile.TemporaryDirectory() as tmpdir:
            config = Config(
                storage=StorageConfig(logs_dir=tmpdir),
                llm=LLMConfig(api_key_env="NONEXISTENT_KEY")
            )
            yield RecordAgent(config)

    def test_classify_intent_confirm(self, agent):
        """测试确认意图"""
        assert agent.classify_intent("确认") == Intent.CONFIRM
        assert agent.classify_intent("保存") == Intent.CONFIRM
        assert agent.classify_intent("好了") == Intent.CONFIRM
        assert agent.classify_intent("OK") == Intent.CONFIRM
        assert agent.classify_intent("ok") == Intent.CONFIRM

    def test_classify_intent_cancel(self, agent):
        """测试取消意图"""
        assert agent.classify_intent("取消") == Intent.CANCEL
        assert agent.classify_intent("放弃") == Intent.CANCEL
        assert agent.classify_intent("不要了") == Intent.CANCEL

    def test_classify_intent_preview(self, agent):
        """测试预览意图"""
        assert agent.classify_intent("预览") == Intent.PREVIEW
        assert agent.classify_intent("看看") == Intent.PREVIEW
        assert agent.classify_intent("显示") == Intent.PREVIEW

    def test_classify_intent_record(self, agent):
        """测试识别记录意图"""
        assert agent.classify_intent("今天完成了项目开发") == Intent.RECORD
        assert agent.classify_intent("今日做了代码审查") == Intent.RECORD
        assert agent.classify_intent("完成了API模块开发") == Intent.RECORD
        assert agent.classify_intent("做了单元测试") == Intent.RECORD
        assert agent.classify_intent("记录一下今天的工作") == Intent.RECORD

    def test_classify_intent_weekly_summary(self, agent):
        """测试识别周报意图"""
        assert agent.classify_intent("生成周报") == Intent.WEEKLY_SUMMARY
        assert agent.classify_intent("本周总结") == Intent.WEEKLY_SUMMARY
        assert agent.classify_intent("我要周报") == Intent.WEEKLY_SUMMARY
        assert agent.classify_intent("周总结") == Intent.WEEKLY_SUMMARY
        assert agent.classify_intent("生成本周总结") == Intent.WEEKLY_SUMMARY

    def test_classify_intent_monthly_summary(self, agent):
        """测试识别月报意图"""
        assert agent.classify_intent("生成月报") == Intent.MONTHLY_SUMMARY
        assert agent.classify_intent("本月总结") == Intent.MONTHLY_SUMMARY
        assert agent.classify_intent("我要月报") == Intent.MONTHLY_SUMMARY
        assert agent.classify_intent("月总结") == Intent.MONTHLY_SUMMARY
        assert agent.classify_intent("生成本月总结") == Intent.MONTHLY_SUMMARY

    def test_classify_intent_query(self, agent):
        """测试识别查询意图"""
        assert agent.classify_intent("上周做了什么") == Intent.QUERY
        assert agent.classify_intent("查看上周工作") == Intent.QUERY
        assert agent.classify_intent("上个月的记录") == Intent.QUERY
        assert agent.classify_intent("查询历史") == Intent.QUERY
        assert agent.classify_intent("有什么记录") == Intent.QUERY

    def test_classify_intent_help(self, agent):
        """测试识别帮助意图（长消息默认为帮助）"""
        long_message = "这是一条很长的消息" * 20
        assert agent.classify_intent(long_message) == Intent.HELP

    def test_classify_intent_short_message_defaults_to_chat(self, agent):
        """测试短消息默认为对话意图"""
        short_message = "测试"
        assert agent.classify_intent(short_message) == Intent.CHAT


class TestRecordAgentProcess:
    """RecordAgent 处理测试类"""

    @pytest.fixture
    def agent(self):
        """创建测试用的 agent 实例"""
        with tempfile.TemporaryDirectory() as tmpdir:
            config = Config(
                storage=StorageConfig(logs_dir=tmpdir),
                llm=LLMConfig(api_key_env="NONEXISTENT_KEY")
            )
            yield RecordAgent(config)

    def test_process_record(self, agent):
        """测试处理记录意图（现在是会话模式）"""
        response = agent.process("今天完成了项目开发")
        # 新的会话模式下，首先会启动会话而不是直接记录
        assert "预览" in response or "补充" in response

    def test_process_weekly_summary_empty(self, agent):
        """测试处理周报意图（无日志）"""
        response = agent.process("生成周报")
        assert "暂无日志记录" in response

    def test_process_monthly_summary_empty(self, agent):
        """测试处理月报意图（无日志）"""
        response = agent.process("生成月报")
        assert "暂无日志记录" in response

    def test_process_query_last_week_empty(self, agent):
        """测试查询上周（无记录）"""
        response = agent.process("上周做了什么")
        assert "暂无记录" in response

    def test_process_query_last_month_empty(self, agent):
        """测试查询上个月（无记录）"""
        response = agent.process("上个月做了什么")
        assert "暂无记录" in response

    def test_process_help(self, agent):
        """测试处理帮助意图"""
        # 使用超过50字符且不匹配任何关键词的消息触发帮助
        response = agent.process("这是一条很长很长的消息内容" * 10)  # 超过50字符
        assert "使用说明" in response or "帮助" in response.lower() or "你可以" in response

    def test_record_and_query(self, agent):
        """测试记录后查询"""
        # 先记录
        agent.process("今天完成了API模块开发")

        # 查询本周（应该能查到）
        response = agent.process("查看本周")
        assert "API模块开发" in response

    def test_record_and_weekly_summary(self, agent):
        """测试记录后生成周报"""
        # 先记录
        agent.process("今天完成了API模块开发")

        # 生成周报（简单版本，无 LLM）
        response = agent.process("生成周报")
        assert "API模块开发" in response or "周工作总结" in response

    def test_record_and_monthly_summary(self, agent):
        """测试记录后生成月报"""
        # 先记录
        agent.process("今天完成了API模块开发")

        # 生成月报（简单版本，无 LLM）
        response = agent.process("生成月报")
        assert "API模块开发" in response or "月工作总结" in response


class TestRecordAgentFormat:
    """RecordAgent 格式化测试类"""

    @pytest.fixture
    def agent(self):
        """创建测试用的 agent 实例"""
        with tempfile.TemporaryDirectory() as tmpdir:
            config = Config(
                storage=StorageConfig(logs_dir=tmpdir),
                llm=LLMConfig(api_key_env="NONEXISTENT_KEY")
            )
            yield RecordAgent(config)

    def test_format_query_result(self, agent):
        """测试查询结果格式化"""
        logs = [
            (date(2026, 3, 10), "周一日志内容"),
            (date(2026, 3, 11), "周二日志内容"),
        ]
        result = agent._format_query_result(logs, "本周")

        assert "本周工作记录" in result
        assert "2026-03-10" in result
        assert "2026-03-11" in result
        assert "周一日志内容" in result
        assert "周二日志内容" in result

    def test_simple_weekly_summary(self, agent):
        """测试简单周报生成"""
        logs = [
            (date(2026, 3, 10), "完成了存储模块"),
            (date(2026, 3, 11), "完成了API模块"),
        ]
        start = date(2026, 3, 9)
        end = date(2026, 3, 15)

        result = agent._simple_weekly_summary(logs, start, end)

        assert "周工作总结" in result
        assert "2026-03-10" in result
        assert "2026-03-11" in result
        assert "完成了存储模块" in result
        assert "完成了API模块" in result

    def test_simple_monthly_summary(self, agent):
        """测试简单月报生成"""
        logs = [
            (date(2026, 3, 1), "月初工作"),
            (date(2026, 3, 15), "月中工作"),
        ]
        start = date(2026, 3, 1)
        end = date(2026, 3, 31)

        result = agent._simple_monthly_summary(logs, start, end)

        assert "月工作总结" in result
        assert "2026 年" in result
        assert "月初工作" in result
        assert "月中工作" in result


class TestSessionManagement:
    """会话管理测试类"""

    def test_start_session(self):
        """测试开始会话"""
        with tempfile.TemporaryDirectory() as tmpdir:
            config = Config()
            config.storage.logs_dir = tmpdir
            agent = RecordAgent(config)

            result = agent.process("今天完成了项目设计", user_id="test-user")

            assert "test-user" in agent.sessions
            assert "预览" in result or "补充" in result

    def test_continue_session(self):
        """测试继续会话"""
        with tempfile.TemporaryDirectory() as tmpdir:
            config = Config()
            config.storage.logs_dir = tmpdir
            agent = RecordAgent(config)

            agent.process("今天完成了项目设计", user_id="test-user")
            result = agent.process("花了大约2小时", user_id="test-user")

            session = agent.sessions["test-user"]
            assert "项目设计" in session.content
            assert "2小时" in session.content

    def test_confirm_session(self):
        """测试确认保存"""
        with tempfile.TemporaryDirectory() as tmpdir:
            config = Config()
            config.storage.logs_dir = tmpdir
            agent = RecordAgent(config)

            agent.process("测试内容", user_id="test-user")
            result = agent.process("确认", user_id="test-user")

            assert "已记录" in result
            assert "test-user" not in agent.sessions

    def test_cancel_session(self):
        """测试取消会话"""
        with tempfile.TemporaryDirectory() as tmpdir:
            config = Config()
            config.storage.logs_dir = tmpdir
            agent = RecordAgent(config)

            agent.process("测试内容", user_id="test-user")
            result = agent.process("取消", user_id="test-user")

            assert "取消" in result or "未保存" in result
            assert "test-user" not in agent.sessions
