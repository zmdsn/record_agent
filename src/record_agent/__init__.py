"""Record Agent - 工作日志记录智能体"""

__version__ = "0.1.0"

from .session import Session
from .config import Config, load_config

__all__ = ["__version__", "Session", "Config", "load_config"]
