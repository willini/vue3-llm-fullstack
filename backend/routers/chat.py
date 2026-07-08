"""
【对话路由】
SSE 流式对话接口、会话 CRUD
支持 temperature / topK / 上下文截断 / 异常分类
"""
from __future__ import annotations

import json
from typing import Optional

from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sse_starlette.sse import EventSourceResponse

from database import get_db
from database.models import Conversation
from services.llm_service import (
    create_llm_service,
    truncate_messages,
    LLMError,
    LLMErrorType,
    estimate_tokens,
)
from services.rag_service import RAGService
from config import settings
from utils.logger import logger

router = APIRouter(prefix="/chat", tags=["对话"])

# 单例 RAG 服务
rag = RAGService()


# =============================================
#  请求 / 响应模型
# =============================================

class ChatCompletionsBody(BaseModel):
    """流式对话请求体"""
    sessionId: str = Field(..., description="会话 ID")
    content: str = Field(..., description="用户输入内容")
    useRag: bool = True
    temperature: float = Field(default=0.7, ge=0.0, le=2.0, description="生成温度")
    topK: int = Field(default=3, ge=1, le=20, description="RAG 检索条数")


# =============================================
#  会话管理
# =============================================

@router.get("/sessions")
async def list_sessions(db: AsyncSession = Depends(get_db)):
    """获取会话列表"""
    result = await db.execute(
        select(Conversation).order_by(Conversation.updated_at.desc())
    )
    sessions = result.scalars().all()
    return [
        {
            "id": s.id,
            "title": s.title,
            "messages": s.messages or [],
            "messageCount": len(s.messages or []),
            "createdAt": s.created_at.isoformat() if s.created_at else None,
            "updatedAt": s.updated_at.isoformat() if s.updated_at else None,
        }
        for s in sessions
    ]


@router.post("/sessions")
async def create_session(db: AsyncSession = Depends(get_db)):
    """创建新会话"""
    session = Conversation(title="新对话", messages=[])
    db.add(session)
    await db.commit()
    await db.refresh(session)
    return {
        "id": session.id,
        "title": session.title,
        "messages": [],
        "createdAt": session.created_at.isoformat() if session.created_at else None,
        "updatedAt": session.updated_at.isoformat() if session.updated_at else None,
    }


@router.delete("/sessions/{session_id}")
async def delete_session(session_id: int, db: AsyncSession = Depends(get_db)):
    """删除会话"""
    result = await db.execute(select(Conversation).where(Conversation.id == session_id))
    session = result.scalar_one_or_none()
    if session:
        await db.delete(session)
        await db.commit()
    return {"ok": True}


# =============================================
#  SSE 流式对话（核心接口）
# =============================================

@router.post("/completions")
async def chat_completions(
    body: ChatCompletionsBody,
    db: AsyncSession = Depends(get_db),
):
    """
    SSE 流式对话接口
    请求体: { sessionId, content, temperature, topK, useRag }
    返回 SSE 事件流，每帧: { content: str, done: bool }
    """
    session_id = int(body.sessionId) if body.sessionId.isdigit() else 0
    content = body.content
    temperature = body.temperature
    top_k = body.topK
    use_rag = body.useRag

    # 1. 获取或创建会话
    result = await db.execute(select(Conversation).where(Conversation.id == session_id))
    session = result.scalar_one_or_none()
    if not session:
        session = Conversation(title="新对话", messages=[])
        db.add(session)
        await db.commit()
        await db.refresh(session)

    # 2. 追加用户消息
    messages = session.messages or []
    messages.append({
        "id": f"user_{len(messages)}",
        "role": "user",
        "content": content,
        "createdAt": int(__import__("time").time() * 1000),
    })

    # 3. RAG 检索增强（使用前端传入的 topK）
    rag_context = ""
    if use_rag:
        try:
            docs = rag.search(content, top_k=top_k)
            if docs:
                context_parts = []
                for i, d in enumerate(docs):
                    source = d.get("metadata", {}).get("filename", f"文档{i+1}")
                    context_parts.append(f"[{source}]\n{d['text']}")
                rag_context = (
                    "你是一个智能答疑助手。请基于以下资料回答问题。\n"
                    "如果资料不足以回答，请如实说明，不要编造。\n\n"
                    + "\n---\n".join(context_parts)
                )
                logger.info("RAG 检索到 {} 条相关文档 (topK={})", len(docs), top_k)
        except Exception as e:
            logger.warning("RAG 检索失败: {}", e)

    # 4. 构建 LLM 消息列表 & 上下文截断
    llm_messages: list[dict] = []
    if rag_context:
        llm_messages.append({"role": "system", "content": rag_context})

    # 取最近 N 轮对话上下文
    history = messages[:]  # 已包含刚追加的用户消息
    llm_messages.extend(history)

    # 上下文截断：估算 token 数，超出窗口则丢弃早期轮次
    total_tokens = sum(estimate_tokens(m.get("content", "")) for m in llm_messages)
    if total_tokens > settings.LLM_CONTEXT_WINDOW:
        logger.warning(
            "上下文超限: {} tokens > {}，执行截断",
            total_tokens, settings.LLM_CONTEXT_WINDOW,
        )
        llm_messages = truncate_messages(
            llm_messages,
            max_context=settings.LLM_CONTEXT_WINDOW,
            reserve_last=3,
        )

    # 5. SSE 事件生成器
    async def event_generator():
        """SSE 事件生成器"""
        llm = create_llm_service()
        full_response = ""

        try:
            async for chunk in llm.chat_stream(
                llm_messages,
                temperature=temperature,
                max_tokens=settings.LLM_MAX_TOKENS,
            ):
                full_response += chunk
                yield _sse_event({"content": chunk, "done": False})

        except LLMError as e:
            logger.error("LLM 流式失败: [{}] {}", e.error_type.value, e.message)
            friendly_msg = _friendly_error(e)
            yield _sse_event({"content": f"\n\n> {friendly_msg}", "done": True})
            return

        except Exception as e:
            logger.error("SSE 生成器异常: {}", e)
            yield _sse_event({"content": f"\n\n> ❌ 服务异常，请稍后重试", "done": True})
            return

        # 6. 保存完整响应到会话
        messages.append({
            "id": f"assistant_{len(messages)}",
            "role": "assistant",
            "content": full_response,
            "createdAt": int(__import__("time").time() * 1000),
        })
        session.messages = messages
        if len(messages) <= 2:
            # 首轮对话自动生成标题（取用户消息前 20 字）
            session.title = content[:30] + ("…" if len(content) > 30 else "")
        await db.commit()

        yield _sse_event({"content": "", "done": True})

    return EventSourceResponse(event_generator())


# =============================================
#  内部工具
# =============================================

def _sse_event(data: dict) -> dict:
    """构造 SSE 事件帧"""
    return {
        "event": "data",
        "data": json.dumps(data, ensure_ascii=False),
    }


def _friendly_error(err: LLMError) -> str:
    """将 LLMError 转为用户友好的错误提示"""
    mapping = {
        LLMErrorType.TIMEOUT: "⏱️ 请求超时，请检查网络或模型状态后重试",
        LLMErrorType.RATE_LIMIT: "⏳ 请求频率超限，请稍后重试",
        LLMErrorType.AUTH_FAILED: "🔑 API Key 配置有误，请在设置中检查",
        LLMErrorType.CONTEXT_OVERFLOW: "📄 对话过长，已自动截断上下文，请重新提问",
        LLMErrorType.SERVICE_UNAVAILABLE: "🔌 AI 服务暂时不可用，请稍后重试",
        LLMErrorType.BAD_REQUEST: f"❌ 请求参数错误: {err.message[:100]}",
        LLMErrorType.UNKNOWN: f"⚠️ 未知错误: {err.message[:100]}",
    }
    return mapping.get(err.error_type, f"⚠️ 错误: {err.message[:100]}")
