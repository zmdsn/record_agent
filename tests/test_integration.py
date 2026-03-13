"""集成测试"""

import pytest
from fastapi.testclient import TestClient
from record_agent.api.server import create_app
from record_agent.config import Config
import tempfile
from datetime import date


def test_full_workflow():
    """测试完整工作流：记录 -> 查询 -> 生成周报"""
    with tempfile.TemporaryDirectory() as tmpdir:
        config = Config()
        config.storage.logs_dir = tmpdir
        app = create_app(config)
        # 使用上下文管理器确保 lifespan 被正确执行
        with TestClient(app) as client:
            # 1. 开始对话
            response = client.post(
                "/v1/chat/completions",
                json={
                    "model": "record-agent",
                    "messages": [{"role": "user", "content": "今天完成了集成测试"}]
                }
            )
            assert response.status_code == 200

            # 2. 确认保存
            response = client.post(
                "/v1/chat/completions",
                json={
                    "model": "record-agent",
                    "messages": [{"role": "user", "content": "确认"}]
                }
            )
            assert response.status_code == 200
            assert "已记录" in response.json()["choices"][0]["message"]["content"]

            # 3. 查询本周
            response = client.post(
                "/v1/chat/completions",
                json={
                    "model": "record-agent",
                    "messages": [{"role": "user", "content": "本周做了什么"}]
                }
            )
            assert response.status_code == 200
            content = response.json()["choices"][0]["message"]["content"]
            assert "本周" in content or "集成测试" in content

            # 4. 生成周报
            response = client.post(
                "/v1/chat/completions",
                json={
                    "model": "record-agent",
                    "messages": [{"role": "user", "content": "生成本周总结"}]
                }
            )
            assert response.status_code == 200
            content = response.json()["choices"][0]["message"]["content"]
            # 应该包含周报或记录内容
            assert "周" in content or "集成测试" in content


def test_record_and_query_monthly():
    """测试记录和月度查询"""
    with tempfile.TemporaryDirectory() as tmpdir:
        config = Config()
        config.storage.logs_dir = tmpdir
        app = create_app(config)
        with TestClient(app) as client:
            # 记录多条日志
            for i in range(3):
                # 开始对话
                response = client.post(
                    "/v1/chat/completions",
                    json={
                        "model": "record-agent",
                        "messages": [{"role": "user", "content": f"今天完成了任务{i+1}"}]
                    }
                )
                assert response.status_code == 200

                # 确认保存
                response = client.post(
                    "/v1/chat/completions",
                    json={
                        "model": "record-agent",
                        "messages": [{"role": "user", "content": "确认"}]
                    }
                )
                assert response.status_code == 200

            # 查询本月
            response = client.post(
                "/v1/chat/completions",
                json={
                    "model": "record-agent",
                    "messages": [{"role": "user", "content": "查看本月日志"}]
                }
            )
            assert response.status_code == 200
            content = response.json()["choices"][0]["message"]["content"]
            # 应该显示本月日志内容
            assert "任务" in content or "记录" in content


def test_help_intent():
    """测试帮助意图"""
    with tempfile.TemporaryDirectory() as tmpdir:
        config = Config()
        config.storage.logs_dir = tmpdir
        app = create_app(config)
        with TestClient(app) as client:
            # 使用较长的消息触发帮助意图（长度>=50且不匹配其他关键词）
            # 注意：不包含"有什么"、"查询"、"今天"、"记录"等关键词
            response = client.post(
                "/v1/chat/completions",
                json={
                    "model": "record-agent",
                    "messages": [{"role": "user", "content": "请介绍一下这个系统的功能和操作方法，我想知道这个工具的详细使用指南和操作流程说明文档，请详细说明一下"}]
                }
            )
            assert response.status_code == 200
            content = response.json()["choices"][0]["message"]["content"]
            # 帮助响应应该包含"使用说明"
            assert "使用说明" in content


def test_empty_period_query():
    """测试空时段查询"""
    with tempfile.TemporaryDirectory() as tmpdir:
        config = Config()
        config.storage.logs_dir = tmpdir
        app = create_app(config)
        with TestClient(app) as client:
            # 查询上周（应该为空）
            response = client.post(
                "/v1/chat/completions",
                json={
                    "model": "record-agent",
                    "messages": [{"role": "user", "content": "上周做了什么"}]
                }
            )
            assert response.status_code == 200
            content = response.json()["choices"][0]["message"]["content"]
            assert "暂无" in content or "无记录" in content
