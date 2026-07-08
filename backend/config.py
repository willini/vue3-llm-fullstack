"""
【配置模块】
FastAPI 应用配置、数据库 URL、LLM 供应商配置等集中管理
支持环境变量覆盖，遵循 12-Factor App 规范
"""
from __future__ import annotations

import os
from pathlib import Path
from typing import ClassVar

from pydantic_settings import BaseSettings

# 项目根目录
ROOT_DIR = Path(__file__).resolve().parent.parent

# 确保数据目录存在
DATA_DIR = ROOT_DIR / "data"
DATA_DIR.mkdir(parents=True, exist_ok=True)


class Settings(BaseSettings):
    """全局配置，环境变量同名覆盖"""

    # ---- FastAPI ----
    APP_NAME: str = "AI 智能答疑平台"
    APP_VERSION: str = "1.0.0"
    DEBUG: bool = True
    HOST: str = "0.0.0.0"
    PORT: int = 8000

    # ---- 数据库 ----
    DATABASE_URL: str = f"sqlite+aiosqlite:///{ROOT_DIR}/data/app.db"

    # ---- LLM 供应商 ----
    LLM_PROVIDER: str = "ollama"  # qwen | deepseek | glm | ollama
    LLM_API_KEY: str = ""
    LLM_API_BASE: str = ""
    LLM_MODEL: str = "qwen2.5:7b"

    # ---- Ollama ----
    OLLAMA_BASE_URL: str = "http://localhost:11434"
    OLLAMA_MODEL: str = "qwen2.5:7b"

    # ---- Chroma 向量库 ----
    CHROMA_PERSIST_DIR: str = str(ROOT_DIR / "data" / "chroma")

    # ---- RAG ----
    CHUNK_SIZE: int = 500
    CHUNK_OVERLAP: int = 50
    TOP_K: int = 3

    # ---- 超时 & 重试 ----
    LLM_TIMEOUT: int = 60  # 秒
    LLM_MAX_RETRIES: int = 3
    LLM_RETRY_DELAY: float = 1.0
    LLM_MAX_TOKENS: int = 4096  # 单次最大输出 token 数
    LLM_CONTEXT_WINDOW: int = 8192  # 上下文窗口（触发截断的阈值）

    # ---- 默认参数 ----
    LLM_TEMPERATURE: float = 0.7

    model_config: ClassVar[dict] = {"env_file": ".env", "extra": "ignore"}


settings = Settings()
