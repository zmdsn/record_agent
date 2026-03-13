import os
import tempfile
from pathlib import Path
import pytest
import yaml
from record_agent.config import (
    Config, ServerConfig, StorageConfig, LLMConfig,
    SchedulerConfig, SchedulerJobConfig, load_config
)


def test_load_config_default():
    """测试加载默认配置"""
    config = load_config()
    assert config.server.host == "127.0.0.1"
    assert config.server.port == 8080
    assert config.storage.logs_dir == "./logs"


def test_config_logs_dir_resolved():
    """测试日志目录路径解析"""
    config = load_config()
    # logs_dir 应该可以转换为 Path
    path = Path(config.storage.logs_dir)
    assert isinstance(path, Path)


def test_llm_config_api_key_from_env():
    """测试 LLM API key 从环境变量读取"""
    os.environ["TEST_API_KEY"] = "test-key-123"
    config = LLMConfig(api_key_env="TEST_API_KEY")
    assert config.api_key == "test-key-123"
    del os.environ["TEST_API_KEY"]


def test_llm_config_api_key_missing():
    """测试 LLM API key 不存在时返回 None"""
    config = LLMConfig(api_key_env="NONEXISTENT_KEY")
    assert config.api_key is None


def test_scheduler_config_with_jobs():
    """测试调度器配置"""
    jobs = [
        SchedulerJobConfig(name="周报", cron="0 20 * * 0", action="weekly_summary")
    ]
    config = SchedulerConfig(enabled=True, jobs=jobs)
    assert config.enabled == True
    assert len(config.jobs) == 1
    assert config.jobs[0].name == "周报"


def test_load_config_from_file():
    """测试从 YAML 文件加载配置"""
    with tempfile.NamedTemporaryFile(mode='w', suffix='.yaml', delete=False) as f:
        f.write("""
server:
  host: "0.0.0.0"
  port: 9000
storage:
  logs_dir: "/tmp/logs"
""")
        f.flush()
        config = load_config(f.name)
        assert config.server.host == "0.0.0.0"
        assert config.server.port == 9000
        assert config.storage.logs_dir == "/tmp/logs"


def test_load_config_yaml_error():
    """测试 YAML 格式错误时抛出异常"""
    with tempfile.NamedTemporaryFile(mode='w', suffix='.yaml', delete=False) as f:
        f.write("""
server:
  host: "0.0.0.0"
  port: [invalid yaml
""")
        f.flush()
        with pytest.raises(yaml.YAMLError):
            load_config(f.name)
