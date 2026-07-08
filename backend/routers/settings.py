"""
【系统设置路由】
环境配置查询、Ollama 健康检查
"""
from __future__ import annotations

from fastapi import APIRouter

from config import settings
from services.ollama_service import OllamaManager

router = APIRouter(prefix="/settings", tags=["系统设置"])

ollama_manager = OllamaManager()


@router.get("/ollama/status")
async def check_ollama():
    """检测 Ollama 服务状态"""
    healthy = await ollama_manager.check_health()
    models = await ollama_manager.list_models() if healthy else []
    return {
        "healthy": healthy,
        "baseUrl": settings.OLLAMA_BASE_URL,
        "models": models,
    }


@router.get("/config")
async def get_config():
    """获取当前配置（脱敏）"""
    return {
        "appName": settings.APP_NAME,
        "appVersion": settings.APP_VERSION,
        "llmProvider": settings.LLM_PROVIDER,
        "llmModel": settings.LLM_MODEL,
        "ollamaBaseUrl": settings.OLLAMA_BASE_URL,
        "ragChunkSize": settings.CHUNK_SIZE,
        "ragTopK": settings.TOP_K,
    }
