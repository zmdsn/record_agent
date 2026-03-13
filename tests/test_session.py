# tests/test_session.py
"""Session 类测试"""

import pytest
from datetime import datetime, timedelta
from record_agent.session import Session


def test_session_initialization():
    """测试会话初始化"""
    session = Session(user_id="test-user")
    assert session.user_id == "test-user"
    assert session.content == ""
    assert len(session.messages) == 0


def test_session_append_content():
    """测试追加内容"""
    session = Session(user_id="test")
    session.append_content("第一段")
    assert session.content == "第一段"

    session.append_content("第二段")
    assert session.content == "第一段\n第二段"


def test_session_add_message():
    """测试添加消息"""
    session = Session(user_id="test")
    session.add_message("user", "你好")
    session.add_message("assistant", "收到")

    assert len(session.messages) == 2
    assert session.messages[0] == {"role": "user", "content": "你好"}
    assert session.messages[1] == {"role": "assistant", "content": "收到"}


def test_session_is_expired():
    """测试超时检查"""
    session = Session(user_id="test")
    assert not session.is_expired(timeout_minutes=15)

    # 模拟超时
    session.last_active = datetime.now() - timedelta(minutes=20)
    assert session.is_expired(timeout_minutes=15)


def test_session_get_preview():
    """测试获取预览"""
    session = Session(user_id="test")
    assert session.get_preview() == "（暂无内容）"

    session.append_content("测试内容")
    assert session.get_preview() == "测试内容"


def test_session_last_active_updates():
    """测试 last_active 自动更新"""
    import time

    session = Session(user_id="test")
    original_time = session.last_active

    time.sleep(0.01)  # 确保时间差异
    session.append_content("新内容")
    assert session.last_active > original_time

    original_time = session.last_active
    time.sleep(0.01)
    session.add_message("user", "测试")
    assert session.last_active > original_time


def test_session_add_message_invalid_role():
    """测试无效角色"""
    session = Session(user_id="test")
    with pytest.raises(ValueError):
        session.add_message("invalid", "测试")
