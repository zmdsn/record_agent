"""FastAPI 服务器"""

from contextlib import asynccontextmanager
from typing import Optional

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from ..config import Config, load_config
from .agent import RecordAgent


def create_app(config: Optional[Config] = None) -> FastAPI:
    """创建 FastAPI 应用

    Args:
        config: 配置对象,如果为 None 则自动加载

    Returns:
        FastAPI 应用实例
    """
    if config is None:
        config = load_config()

    agent = RecordAgent(config)

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        app.state.agent = agent
        app.state.config = config
        yield

    app = FastAPI(
        title="Record Agent",
        description="工作日志记录智能体",
        version="0.1.0",
        lifespan=lifespan
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    from .openai_compat import router
    app.include_router(router, prefix="/v1")

    return app


# 默认应用实例
app = create_app()
