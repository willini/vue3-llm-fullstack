"""
【LLM 服务模块】
统一封装多厂商 LLM API，支持公有云 + 本地 Ollama 双模式
内置超时、重试、请求耗时日志、上下文截断、异常分类
"""
from __future__ import annotations

import asyncio
import json
import time
from abc import ABC, abstractmethod
from dataclasses import dataclass
from enum import Enum
from typing import AsyncGenerator, Optional

import httpx
from loguru import logger

from config import settings


# =============================================
#  异常定义
# =============================================

class LLMErrorType(str, Enum):
    TIMEOUT = "timeout"
    RATE_LIMIT = "rate_limit"
    AUTH_FAILED = "auth_failed"
    CONTEXT_OVERFLOW = "context_overflow"
    SERVICE_UNAVAILABLE = "service_unavailable"
    BAD_REQUEST = "bad_request"
    UNKNOWN = "unknown"


@dataclass
class LLMError(Exception):
    """LLM 调用异常（携带分类信息）"""
    error_type: LLMErrorType
    message: str
    status_code: Optional[int] = None

    def to_dict(self) -> dict:
        return {
            "error_type": self.error_type.value,
            "message": self.message,
            "status_code": self.status_code,
        }


# =============================================
#  上下文截断工具
# =============================================

def estimate_tokens(text: str) -> int:
    """粗略估算 token 数（中文 ~1.5 chars/token，英文 ~4 chars/token）"""
    import re
    # 中文字符计数
    cn_chars = len(re.findall(r'[\u4e00-\u9fff\u3000-\u303f\uff00-\uffef]', text))
    # 非中文字符按 4:1 估算
    other_chars = len(text) - cn_chars
    return int(cn_chars * 1.5 + other_chars / 4)


def truncate_messages(
    messages: list[dict],
    max_context: int,
    reserve_last: int = 2,
) -> list[dict]:
    """
    上下文截断：保留 system 消息 + 最近的 reserve_last 轮对话
    如果仍超出 max_context，继续丢弃最旧的 user/assistant 轮次
    """
    if not messages:
        return messages

    # 分离 system 和 普通消息
    system_msgs = [m for m in messages if m.get("role") == "system"]
    others = [m for m in messages if m.get("role") != "system"]

    total_tokens = sum(estimate_tokens(m.get("content", "")) for m in system_msgs)

    # 从末尾向前保留，直到接近上下文上限
    kept: list[dict] = []
    for msg in reversed(others):
        msg_tokens = estimate_tokens(msg.get("content", ""))
        if total_tokens + msg_tokens > max_context and len(kept) >= reserve_last:
            logger.warning(
                "上下文截断: 丢弃了 {} 轮早期消息 (total_tokens≈{})",
                len(others) - len(kept),
                total_tokens,
            )
            break
        kept.insert(0, msg)
        total_tokens += msg_tokens

    result = system_msgs + kept
    logger.debug("截断后消息数: {} (≈{} tokens)", len(result), total_tokens)
    return result


# =============================================
#  重试 & 日志装饰器
# =============================================

async def _request_with_retry(
    client: httpx.AsyncClient,
    method: str,
    url: str,
    *,
    json_body: Optional[dict] = None,
    headers: Optional[dict] = None,
    stream: bool = False,
) -> httpx.Response:
    """
    统一 HTTP 请求包装：
    - 超时控制
    - 自动重试（指数退避）
    - 请求耗时日志
    - 异常分类
    """
    last_error: Optional[Exception] = None
    start_time = time.monotonic()

    for attempt in range(1, settings.LLM_MAX_RETRIES + 2):  # 首次 + retry 次
        try:
            if stream:
                # 流式请求：build_request + send(stream=True)
                request = client.build_request(
                    method, url, json=json_body, headers=headers,
                )
                response = await client.send(request, stream=True)
                if response.is_error:
                    raise httpx.HTTPStatusError(
                        f"HTTP {response.status_code}",
                        request=request,
                        response=response,
                    )
                return response
            else:
                response = await client.request(
                    method, url, json=json_body, headers=headers
                )
                duration = time.monotonic() - start_time
                logger.info(
                    "LLM 请求完成: {} {} | status={} | duration={:.2f}s | attempt={}/{}",
                    method, url.split("/")[-1], response.status_code,
                    duration, attempt, settings.LLM_MAX_RETRIES + 1,
                )
                return _check_response(response)

        except httpx.TimeoutException as e:
            last_error = LLMError(LLMErrorType.TIMEOUT, f"请求超时 ({settings.LLM_TIMEOUT}s)")
            logger.warning("LLM 请求超时 (attempt {}/{}): {}", attempt, settings.LLM_MAX_RETRIES + 1, e)

        except httpx.HTTPStatusError as e:
            resp = e.response
            resp_text = await resp.aread() if stream else resp.text
            error_info = _classify_error(resp.status_code, resp_text)
            last_error = error_info

            # 不可重试的错误直接抛出
            if error_info.error_type in (LLMErrorType.AUTH_FAILED, LLMErrorType.BAD_REQUEST):
                raise last_error

            logger.warning(
                "LLM 请求异常 (attempt {}/{}): {} {}",
                attempt, settings.LLM_MAX_RETRIES + 1,
                error_info.error_type.value, error_info.message[:120],
            )

        except httpx.RequestError as e:
            last_error = LLMError(LLMErrorType.SERVICE_UNAVAILABLE, f"网络错误: {e}")
            logger.warning("LLM 网络错误 (attempt {}/{}): {}", attempt, settings.LLM_MAX_RETRIES + 1, e)

        except LLMError:
            raise  # 已分类错误直接透传

        except Exception as e:
            last_error = LLMError(LLMErrorType.UNKNOWN, str(e))
            logger.error("LLM 未知错误 (attempt {}/{}): {}", attempt, settings.LLM_MAX_RETRIES + 1, e)

        # 非最后一次尝试时等待后重试
        if attempt < settings.LLM_MAX_RETRIES + 1:
            delay = settings.LLM_RETRY_DELAY * (2 ** (attempt - 1))
            logger.info("等待 {:.1f}s 后重试...", delay)
            await asyncio.sleep(delay)

    # 所有重试耗尽
    final_error = last_error or LLMError(LLMErrorType.UNKNOWN, "请求失败")
    duration = time.monotonic() - start_time
    logger.error("LLM 请求最终失败 (duration={:.2f}s): {}", duration, final_error.message)
    raise final_error


def _classify_error(status_code: int, body_text: str) -> LLMError:
    """根据 HTTP 状态码和响应体分类错误"""
    body_lower = body_text.lower() if body_text else ""

    if status_code == 401 or status_code == 403:
        return LLMError(LLMErrorType.AUTH_FAILED, "API Key 无效或无权限", status_code)

    if status_code == 429 or "rate limit" in body_lower or "too many requests" in body_lower:
        return LLMError(LLMErrorType.RATE_LIMIT, "请求频率超限", status_code)

    if status_code == 400 and (
        "context length" in body_lower
        or "maximum context" in body_lower
        or "token" in body_lower and "exceed" in body_lower
    ):
        return LLMError(LLMErrorType.CONTEXT_OVERFLOW, "上下文长度超限", status_code)

    if status_code >= 500:
        return LLMError(LLMErrorType.SERVICE_UNAVAILABLE, f"服务端错误 ({status_code})", status_code)

    return LLMError(LLMErrorType.BAD_REQUEST, f"请求错误 ({status_code}): {body_text[:200]}", status_code)


def _check_response(response: httpx.Response) -> httpx.Response:
    """检查响应状态码"""
    if response.is_error:
        raise httpx.HTTPStatusError(
            f"HTTP {response.status_code}",
            request=response.request,
            response=response,
        )
    return response


# =============================================
#  抽象基类 & 各厂商实现
# =============================================

class LLMService(ABC):
    """LLM 服务抽象基类"""

    def __init__(self, model: str, api_key: str, api_base: str):
        self.model = model
        self.api_key = api_key
        self.api_base = api_base.rstrip("/")

    @abstractmethod
    async def chat_stream(
        self, messages: list[dict], temperature: float = 0.7, **kwargs
    ) -> AsyncGenerator[str, None]:
        """流式对话，逐个 yield 文本片段"""
        ...

    @abstractmethod
    async def chat(
        self, messages: list[dict], temperature: float = 0.7, **kwargs
    ) -> str:
        """非流式对话，返回完整文本"""
        ...

    def _make_client(self) -> httpx.AsyncClient:
        """创建带超时的 HTTP 客户端"""
        return httpx.AsyncClient(
            timeout=httpx.Timeout(
                connect=15.0,
                write=30.0,
                read=settings.LLM_TIMEOUT,
                pool=10.0,
            ),
        )


class OllamaService(LLMService):
    """Ollama 本地模型服务"""

    def __init__(self):
        super().__init__(
            model=settings.OLLAMA_MODEL,
            api_key="",
            api_base=settings.OLLAMA_BASE_URL,
        )

    async def chat_stream(
        self, messages: list[dict], temperature: float = 0.7, **kwargs
    ) -> AsyncGenerator[str, None]:
        url = f"{self.api_base}/api/chat"
        payload = {
            "model": self.model,
            "messages": messages,
            "stream": True,
            "options": {
                "temperature": temperature,
                "num_predict": kwargs.get("max_tokens", settings.LLM_MAX_TOKENS),
            },
        }

        start_time = time.monotonic()
        total_chars = 0

        try:
            async with self._make_client() as client:
                response = await _request_with_retry(
                    client, "POST", url, json_body=payload, stream=True,
                )
                async with response:
                    async for line in response.aiter_lines():
                        if not line.strip():
                            continue
                        try:
                            data = json.loads(line)
                            if content := data.get("message", {}).get("content", ""):
                                total_chars += len(content)
                                yield content
                        except json.JSONDecodeError:
                            continue

        except LLMError:
            raise
        except Exception as e:
            raise LLMError(LLMErrorType.UNKNOWN, f"Ollama 流式请求失败: {e}") from e
        finally:
            duration = time.monotonic() - start_time
            logger.info(
                "Ollama 流式完成: model={} | chars={} | duration={:.2f}s",
                self.model, total_chars, duration,
            )

    async def chat(
        self, messages: list[dict], temperature: float = 0.7, **kwargs
    ) -> str:
        url = f"{self.api_base}/api/chat"
        payload = {
            "model": self.model,
            "messages": messages,
            "stream": False,
            "options": {
                "temperature": temperature,
                "num_predict": kwargs.get("max_tokens", settings.LLM_MAX_TOKENS),
            },
        }

        start_time = time.monotonic()
        try:
            async with self._make_client() as client:
                response = await _request_with_retry(
                    client, "POST", url, json_body=payload,
                )
                data = response.json()
                content = data.get("message", {}).get("content", "")
                duration = time.monotonic() - start_time
                logger.info(
                    "Ollama 对话完成: model={} | {} chars | {:.2f}s",
                    self.model, len(content), duration,
                )
                return content
        except LLMError:
            raise
        except Exception as e:
            raise LLMError(LLMErrorType.UNKNOWN, f"Ollama 请求失败: {e}") from e


class OpenAIStyleService(LLMService):
    """兼容 OpenAI API 风格的云厂商服务（通义千问 / DeepSeek / GLM）"""

    async def _request_chat(
        self, messages: list[dict], stream: bool,
        temperature: float = 0.7, **kwargs,
    ) -> httpx.Response:
        url = f"{self.api_base}/v1/chat/completions"
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        }
        payload = {
            "model": self.model,
            "messages": messages,
            "stream": stream,
            "temperature": temperature,
            "max_tokens": kwargs.get("max_tokens", settings.LLM_MAX_TOKENS),
        }

        client = self._make_client()
        if stream:
            return await _request_with_retry(
                client, "POST", url, json_body=payload, headers=headers, stream=True,
            )
        else:
            return await _request_with_retry(
                client, "POST", url, json_body=payload, headers=headers,
            )

    async def chat_stream(
        self, messages: list[dict], temperature: float = 0.7, **kwargs
    ) -> AsyncGenerator[str, None]:
        start_time = time.monotonic()
        total_chars = 0

        try:
            response = await self._request_chat(messages, stream=True, temperature=temperature, **kwargs)
            async with response:
                async for line in response.aiter_lines():
                    if not line.startswith("data: "):
                        continue
                    data_str = line[6:].strip()
                    if data_str == "[DONE]":
                        break
                    try:
                        data = json.loads(data_str)
                        if content := data.get("choices", [{}])[0].get("delta", {}).get("content", ""):
                            total_chars += len(content)
                            yield content
                    except json.JSONDecodeError:
                        continue

        except LLMError:
            raise
        except Exception as e:
            raise LLMError(LLMErrorType.UNKNOWN, f"流式请求失败: {e}") from e
        finally:
            duration = time.monotonic() - start_time
            logger.info(
                "流式完成: model={} | chars={} | duration={:.2f}s",
                self.model, total_chars, duration,
            )

    async def chat(
        self, messages: list[dict], temperature: float = 0.7, **kwargs
    ) -> str:
        start_time = time.monotonic()
        try:
            response = await self._request_chat(messages, stream=False, temperature=temperature, **kwargs)
            data = response.json()
            content = data.get("choices", [{}])[0].get("message", {}).get("content", "")
            duration = time.monotonic() - start_time
            logger.info(
                "对话完成: model={} | {} chars | {:.2f}s",
                self.model, len(content), duration,
            )
            return content
        except LLMError:
            raise
        except Exception as e:
            raise LLMError(LLMErrorType.UNKNOWN, f"对话请求失败: {e}") from e


# =============================================
#  工厂方法
# =============================================

def create_llm_service() -> LLMService:
    """工厂方法：根据配置创建对应 LLM 服务实例"""
    provider = settings.LLM_PROVIDER.lower()
    if provider == "ollama":
        logger.info("使用 Ollama 本地模型: {}", settings.OLLAMA_MODEL)
        return OllamaService()
    elif provider == "qwen":
        logger.info("使用通义千问: {}", settings.LLM_MODEL)
        return OpenAIStyleService(
            settings.LLM_MODEL,
            settings.LLM_API_KEY,
            "https://dashscope.aliyuncs.com/compatible-mode",
        )
    elif provider == "deepseek":
        logger.info("使用 DeepSeek: {}", settings.LLM_MODEL)
        return OpenAIStyleService(
            settings.LLM_MODEL,
            settings.LLM_API_KEY,
            "https://api.deepseek.com",
        )
    elif provider == "glm":
        logger.info("使用 GLM: {}", settings.LLM_MODEL)
        return OpenAIStyleService(
            settings.LLM_MODEL,
            settings.LLM_API_KEY,
            "https://open.bigmodel.cn/api/paas/v4",
        )
    else:
        logger.warning("未知 LLM 供应商: {}，回退到 Ollama", provider)
        return OllamaService()
