"""
【Ollama 管理服务】
检测本地 Ollama 服务状态、拉取模型列表
"""
from __future__ import annotations

import httpx
from loguru import logger

from config import settings


class OllamaManager:
    """Ollama 运行状态管理"""

    def __init__(self):
        self.base_url = settings.OLLAMA_BASE_URL

    async def check_health(self) -> bool:
        """检测 Ollama 服务是否存活"""
        try:
            async with httpx.AsyncClient(timeout=5) as client:
                response = await client.get(f"{self.base_url}/api/tags")
                return response.status_code == 200
        except Exception as e:
            logger.warning("Ollama 连接失败: {}", e)
            return False

    async def list_models(self) -> list[str]:
        """获取已安装模型列表"""
        try:
            async with httpx.AsyncClient(timeout=10) as client:
                response = await client.get(f"{self.base_url}/api/tags")
                response.raise_for_status()
                data = response.json()
                return [m["name"] for m in data.get("models", [])]
        except Exception as e:
            logger.error("获取 Ollama 模型列表失败: {}", e)
            return []

    async def pull_model(self, model_name: str) -> bool:
        """拉取模型（阻塞任务）"""
        try:
            async with httpx.AsyncClient(timeout=300) as client:
                payload = {"name": model_name}
                async with client.stream("POST", f"{self.base_url}/api/pull", json=payload) as response:
                    response.raise_for_status()
                    # 消费流直到完成
                    async for _ in response.aiter_lines():
                        pass
                logger.info("模型拉取完成: {}", model_name)
                return True
        except Exception as e:
            logger.error("模型拉取失败: {}: {}", model_name, e)
            return False
