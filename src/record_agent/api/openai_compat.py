"""OpenAI 兼容 API"""

from fastapi import APIRouter, Request, HTTPException
from fastapi.responses import StreamingResponse
from pydantic import BaseModel
from typing import Optional, List
import json
import time
import uuid

router = APIRouter()


class Message(BaseModel):
    role: str
    content: str


class ChatRequest(BaseModel):
    model: str = "record-agent"
    messages: List[Message]
    stream: bool = False
    user: Optional[str] = None


class ChatResponse(BaseModel):
    id: str
    object: str = "chat.completion"
    created: int
    model: str
    choices: List[dict]
    usage: Optional[dict] = None


@router.post("/chat/completions")
async def chat_completions(request: Request, body: ChatRequest):
    """聊天补全接口"""
    agent = request.app.state.agent

    user_message = ""
    for msg in reversed(body.messages):
        if msg.role == "user":
            user_message = msg.content
            break

    if not user_message:
        user_message = "帮助"

    user_id = body.user or "default"
    response_content = agent.process(user_message, user_id=user_id)

    if body.stream:
        async def generate():
            chunk_id = f"chatcmpl-{uuid.uuid4().hex[:8]}"
            created = int(time.time())

            for char in response_content:
                chunk = {
                    "id": chunk_id,
                    "object": "chat.completion.chunk",
                    "created": created,
                    "model": body.model,
                    "choices": [{
                        "index": 0,
                        "delta": {"content": char},
                        "finish_reason": None
                    }]
                }
                yield f"data: {json.dumps(chunk)}\n\n"

            chunk = {
                "id": chunk_id,
                "object": "chat.completion.chunk",
                "created": created,
                "model": body.model,
                "choices": [{
                    "index": 0,
                    "delta": {},
                    "finish_reason": "stop"
                }]
            }
            yield f"data: {json.dumps(chunk)}\n\n"
            yield "data: [DONE]\n\n"

        return StreamingResponse(generate(), media_type="text/event-stream")

    return ChatResponse(
        id=f"chatcmpl-{uuid.uuid4().hex[:8]}",
        created=int(time.time()),
        model=body.model,
        choices=[{
            "index": 0,
            "message": {"role": "assistant", "content": response_content},
            "finish_reason": "stop"
        }],
        usage={
            "prompt_tokens": len(user_message),
            "completion_tokens": len(response_content),
            "total_tokens": len(user_message) + len(response_content)
        }
    )


@router.get("/models")
async def list_models():
    """列出可用模型"""
    return {
        "object": "list",
        "data": [{"id": "record-agent", "object": "model", "created": 1700000000, "owned_by": "local"}]
    }


@router.get("/models/{model_id}")
async def get_model(model_id: str):
    """获取模型信息"""
    if model_id != "record-agent":
        raise HTTPException(status_code=404, detail="Model not found")
    return {"id": model_id, "object": "model", "created": 1700000000, "owned_by": "local"}
