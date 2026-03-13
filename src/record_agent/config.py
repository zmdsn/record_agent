"""配置管理模块"""

from dataclasses import dataclass, field
from pathlib import Path
from typing import Optional
import os
import yaml


@dataclass
class ServerConfig:
    """服务器配置"""
    host: str = "127.0.0.1"
    port: int = 8080


@dataclass
class StorageConfig:
    """存储配置"""
    logs_dir: str = "./logs"


@dataclass
class LLMConfig:
    """LLM 配置"""
    provider: str = "openai"
    model: str = "gpt-4o-mini"
    api_key_env: str = "OPENAI_API_KEY"

    @property
    def api_key(self) -> Optional[str]:
        """从环境变量获取 API key"""
        return os.getenv(self.api_key_env)


@dataclass
class SchedulerJobConfig:
    """调度任务配置"""
    name: str
    cron: str
    action: str


@dataclass
class SchedulerConfig:
    """调度器配置"""
    enabled: bool = True
    jobs: list[SchedulerJobConfig] = field(default_factory=list)


@dataclass
class Config:
    """主配置类"""
    server: ServerConfig = field(default_factory=ServerConfig)
    storage: StorageConfig = field(default_factory=StorageConfig)
    llm: LLMConfig = field(default_factory=LLMConfig)
    scheduler: SchedulerConfig = field(default_factory=SchedulerConfig)


def load_config(config_path: str = "config.yaml") -> Config:
    """加载配置文件

    Args:
        config_path: 配置文件路径，默认为 config.yaml

    Returns:
        Config: 配置对象，如果文件不存在或解析失败则返回默认配置

    Raises:
        yaml.YAMLError: 当配置文件格式错误时抛出
    """
    path = Path(config_path)
    if not path.exists():
        return Config()

    try:
        with open(path, "r", encoding="utf-8") as f:
            data = yaml.safe_load(f) or {}
    except yaml.YAMLError as e:
        raise yaml.YAMLError(f"配置文件格式错误: {config_path}\n{e}") from e

    server = ServerConfig(**data.get("server", {}))
    storage = StorageConfig(**data.get("storage", {}))
    llm = LLMConfig(**data.get("llm", {}))

    scheduler_data = data.get("scheduler", {})
    jobs = [
        SchedulerJobConfig(**job)
        for job in scheduler_data.get("jobs", [])
    ]
    scheduler = SchedulerConfig(
        enabled=scheduler_data.get("enabled", True),
        jobs=jobs
    )

    return Config(server=server, storage=storage, llm=llm, scheduler=scheduler)
