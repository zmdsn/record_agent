"""总结生成模块测试"""

from datetime import date
from unittest.mock import Mock, patch, MagicMock
import pytest

from record_agent.summarizer import SummaryGenerator
from record_agent.summarizer.generator import SummaryGenerator as SG


class TestSummaryGenerator:
    """SummaryGenerator 测试类"""

    def test_init_default_params(self):
        """测试默认参数初始化"""
        with patch('record_agent.summarizer.generator.OpenAI'):
            generator = SummaryGenerator()
            assert generator.provider == "openai"
            assert generator.model == "gpt-4o-mini"

    def test_init_custom_params(self):
        """测试自定义参数初始化"""
        with patch('record_agent.summarizer.generator.OpenAI') as mock_openai:
            generator = SummaryGenerator(
                provider="openai",
                model="gpt-4",
                api_key="test-key",
                base_url="https://api.example.com"
            )
            assert generator.provider == "openai"
            assert generator.model == "gpt-4"
            mock_openai.assert_called_once_with(
                api_key="test-key",
                base_url="https://api.example.com"
            )

    def test_format_logs_for_summary(self):
        """测试日志格式化"""
        with patch('record_agent.summarizer.generator.OpenAI'):
            generator = SummaryGenerator()

            logs = [
                (date(2024, 1, 15), "完成了功能 A 的开发"),
                (date(2024, 1, 16), "修复了 Bug B"),
                (date(2024, 1, 17), "代码审查和优化"),
            ]

            result = generator._format_logs(logs)

            assert "### 2024-01-15" in result
            assert "完成了功能 A 的开发" in result
            assert "### 2024-01-16" in result
            assert "修复了 Bug B" in result
            assert "### 2024-01-17" in result
            assert "代码审查和优化" in result

    def test_format_logs_empty(self):
        """测试空日志格式化"""
        with patch('record_agent.summarizer.generator.OpenAI'):
            generator = SummaryGenerator()

            result = generator._format_logs([])
            assert result == ""

    def test_get_week_number(self):
        """测试获取周数"""
        with patch('record_agent.summarizer.generator.OpenAI'):
            generator = SummaryGenerator()

            # 2024年1月1日是第1周
            assert generator._get_week_number(date(2024, 1, 1)) == 1
            # 2024年1月15日是第3周
            assert generator._get_week_number(date(2024, 1, 15)) == 3
            # 2024年12月31日
            week_num = generator._get_week_number(date(2024, 12, 31))
            assert week_num >= 1 and week_num <= 53

    def test_generate_weekly_summary(self):
        """测试生成周报"""
        mock_response = Mock()
        mock_response.choices = [Mock()]
        mock_response.choices[0].message.content = "# 2024 年第 3 周工作总结\n\n> 时间范围: 2024-01-15 ~ 2024-01-19\n\n## 本周概要\n\n本周主要完成了功能开发和 Bug 修复工作。"

        mock_client = Mock()
        mock_client.chat.completions.create.return_value = mock_response

        with patch('record_agent.summarizer.generator.OpenAI', return_value=mock_client):
            generator = SummaryGenerator(model="gpt-4o-mini")

            logs = [
                (date(2024, 1, 15), "完成了功能 A 的开发"),
                (date(2024, 1, 16), "修复了 Bug B"),
            ]

            result = generator.generate_weekly_summary(
                logs=logs,
                start=date(2024, 1, 15),
                end=date(2024, 1, 19)
            )

            assert "2024 年第 3 周工作总结" in result
            mock_client.chat.completions.create.assert_called_once()

            # 验证调用参数
            call_args = mock_client.chat.completions.create.call_args
            assert call_args.kwargs["model"] == "gpt-4o-mini"
            messages = call_args.kwargs["messages"]
            assert len(messages) == 1
            assert messages[0]["role"] == "user"

    def test_generate_monthly_summary(self):
        """测试生成月报"""
        mock_response = Mock()
        mock_response.choices = [Mock()]
        mock_response.choices[0].message.content = "# 2024 年 1 月工作总结\n\n## 月度概要\n\n本月主要完成了多个功能的开发和优化。"

        mock_client = Mock()
        mock_client.chat.completions.create.return_value = mock_response

        with patch('record_agent.summarizer.generator.OpenAI', return_value=mock_client):
            generator = SummaryGenerator(model="gpt-4o-mini")

            logs = [
                (date(2024, 1, 15), "完成了功能 A 的开发"),
                (date(2024, 1, 20), "完成了功能 B 的开发"),
            ]

            result = generator.generate_monthly_summary(
                logs=logs,
                start=date(2024, 1, 1),
                end=date(2024, 1, 31)
            )

            assert "2024 年 1 月工作总结" in result
            mock_client.chat.completions.create.assert_called_once()

    def test_weekly_prompt_contains_all_info(self):
        """测试周报 prompt 包含所有必要信息"""
        mock_response = Mock()
        mock_response.choices = [Mock()]
        mock_response.choices[0].message.content = "Summary"

        mock_client = Mock()
        mock_client.chat.completions.create.return_value = mock_response

        with patch('record_agent.summarizer.generator.OpenAI', return_value=mock_client):
            generator = SummaryGenerator()

            logs = [(date(2024, 1, 15), "Test log")]
            generator.generate_weekly_summary(
                logs=logs,
                start=date(2024, 1, 15),
                end=date(2024, 1, 19)
            )

            call_args = mock_client.chat.completions.create.call_args
            prompt = call_args.kwargs["messages"][0]["content"]

            # 验证 prompt 包含所有关键信息
            assert "2024-01-15" in prompt  # start date
            assert "2024-01-19" in prompt  # end date
            assert "2024" in prompt  # year
            assert "3" in prompt  # week number
            assert "Test log" in prompt  # log content

    def test_monthly_prompt_contains_all_info(self):
        """测试月报 prompt 包含所有必要信息"""
        mock_response = Mock()
        mock_response.choices = [Mock()]
        mock_response.choices[0].message.content = "Summary"

        mock_client = Mock()
        mock_client.chat.completions.create.return_value = mock_response

        with patch('record_agent.summarizer.generator.OpenAI', return_value=mock_client):
            generator = SummaryGenerator()

            logs = [(date(2024, 2, 15), "Test log")]
            generator.generate_monthly_summary(
                logs=logs,
                start=date(2024, 2, 1),
                end=date(2024, 2, 29)
            )

            call_args = mock_client.chat.completions.create.call_args
            prompt = call_args.kwargs["messages"][0]["content"]

            # 验证 prompt 包含所有关键信息
            assert "2024-02-01" in prompt  # start date
            assert "2024-02-29" in prompt  # end date
            assert "2024" in prompt  # year
            assert "2" in prompt  # month
            assert "Test log" in prompt  # log content

    def test_generate_with_custom_model(self):
        """测试使用自定义模型生成"""
        mock_response = Mock()
        mock_response.choices = [Mock()]
        mock_response.choices[0].message.content = "Summary"

        mock_client = Mock()
        mock_client.chat.completions.create.return_value = mock_response

        with patch('record_agent.summarizer.generator.OpenAI', return_value=mock_client):
            generator = SummaryGenerator(model="gpt-4")

            logs = [(date(2024, 1, 15), "Test")]
            generator.generate_weekly_summary(
                logs=logs,
                start=date(2024, 1, 15),
                end=date(2024, 1, 19)
            )

            call_args = mock_client.chat.completions.create.call_args
            assert call_args.kwargs["model"] == "gpt-4"
