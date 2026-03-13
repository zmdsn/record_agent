"""测试 API 服务器"""

import pytest
import tempfile
from fastapi.testclient import TestClient
from record_agent.api import create_app
from record_agent.config import Config


@pytest.fixture
def client():
    """创建测试客户端"""
    config = Config()
    app = create_app(config)
    # 使用上下文管理器确保 lifespan 被正确执行
    with TestClient(app) as test_client:
        yield test_client


def test_chat_completions_record(client):
    """测试记录日志"""
    # 开始对话
    response = client.post(
        "/v1/chat/completions",
        json={
            "model": "record-agent",
            "messages": [{"role": "user", "content": "今天完成了项目设计"}],
            "stream": False
        }
    )

    assert response.status_code == 200
    data = response.json()
    assert data["object"] == "chat.completion"
    assert data["model"] == "record-agent"
    assert len(data["choices"]) == 1
    assert data["choices"][0]["message"]["role"] == "assistant"
    # 应该进入对话模式，显示预览
    assert "预览" in data["choices"][0]["message"]["content"] or "补充" in data["choices"][0]["message"]["content"]

    # 确认保存
    response = client.post(
        "/v1/chat/completions",
        json={
            "model": "record-agent",
            "messages": [{"role": "user", "content": "确认"}],
            "stream": False
        }
    )
    assert response.status_code == 200
    data = response.json()
    assert "已记录" in data["choices"][0]["message"]["content"]


def test_list_models(client):
    """测试模型列表"""
    response = client.get("/v1/models")

    assert response.status_code == 200
    data = response.json()
    assert data["object"] == "list"
    assert len(data["data"]) == 1
    assert data["data"][0]["id"] == "record-agent"


def test_get_model(client):
    """测试获取模型信息"""
    response = client.get("/v1/models/record-agent")

    assert response.status_code == 200
    data = response.json()
    assert data["id"] == "record-agent"
    assert data["object"] == "model"


def test_chat_completions_stream(client):
    """测试流式响应"""
    response = client.post(
        "/v1/chat/completions",
        json={
            "model": "record-agent",
            "messages": [{"role": "user", "content": "帮助"}],
            "stream": True
        }
    )

    assert response.status_code == 200
    assert response.headers["content-type"] == "text/event-stream; charset=utf-8"


def test_get_model_not_found(client):
    """测试获取不存在的模型"""
    response = client.get("/v1/models/unknown-model")

    assert response.status_code == 404
    data = response.json()
    assert data["detail"] == "Model not found"


def test_chat_with_user_param():
    """测试 user 参数隔离会话"""
    with tempfile.TemporaryDirectory() as tmpdir:
        config = Config()
        config.storage.logs_dir = tmpdir
        app = create_app(config)
        # 使用上下文管理器确保 lifespan 被正确执行
        with TestClient(app) as client:

            # 用户 A 开始会话
            response = client.post(
                "/v1/chat/completions",
                json={
                    "model": "record-agent",
                    "messages": [{"role": "user", "content": "用户A的内容"}],
                    "user": "user-a"
                }
            )
            assert response.status_code == 200

            # 用户 B 开始会话
            response = client.post(
                "/v1/chat/completions",
                json={
                    "model": "record-agent",
                    "messages": [{"role": "user", "content": "用户B的内容"}],
                    "user": "user-b"
                }
            )
            assert response.status_code == 200

            # 用户 A 继续会话 - 应该看到之前的内容
            response = client.post(
                "/v1/chat/completions",
                json={
                    "model": "record-agent",
                    "messages": [{"role": "user", "content": "继续A"}],
                    "user": "user-a"
                }
            )
            assert response.status_code == 200
            content = response.json()["choices"][0]["message"]["content"]
            assert "用户A" in content or "预览" in content
