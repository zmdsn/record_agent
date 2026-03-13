"""测试 CLI 入口"""

from click.testing import CliRunner

from record_agent.main import cli


def test_cli_help():
    """测试帮助信息"""
    runner = CliRunner()
    result = runner.invoke(cli, ["--help"])
    assert result.exit_code == 0
    assert "Record Agent" in result.output


def test_cli_version():
    """测试版本信息"""
    runner = CliRunner()
    result = runner.invoke(cli, ["--version"])
    assert result.exit_code == 0
    assert "0.1.0" in result.output


def test_serve_help():
    """测试 serve 命令帮助"""
    runner = CliRunner()
    result = runner.invoke(cli, ["serve", "--help"])
    assert result.exit_code == 0
    assert "启动 API 服务" in result.output
    assert "--host" in result.output
    assert "--port" in result.output
    assert "--with-scheduler" in result.output


def test_scheduler_help():
    """测试 scheduler 命令帮助"""
    runner = CliRunner()
    result = runner.invoke(cli, ["scheduler", "--help"])
    assert result.exit_code == 0
    assert "启动调度器" in result.output


def test_record_help():
    """测试 record 命令帮助"""
    runner = CliRunner()
    result = runner.invoke(cli, ["record", "--help"])
    assert result.exit_code == 0
    assert "快速记录日志" in result.output


def test_report_help():
    """测试 report 命令帮助"""
    runner = CliRunner()
    result = runner.invoke(cli, ["report", "--help"])
    assert result.exit_code == 0
    assert "生成报告" in result.output
    assert "week" in result.output
    assert "month" in result.output
