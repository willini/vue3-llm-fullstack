"""
【日志工具模块】
使用 loguru 统一日志输出格式
"""
from __future__ import annotations

import sys
from pathlib import Path

from loguru import logger

# 移除默认 handler
logger.remove()

# 控制台输出
logger.add(
    sys.stdout,
    format="<green>{time:YYYY-MM-DD HH:mm:ss.SSS}</green> | <level>{level:5}</level> | <cyan>{name}</cyan>:<cyan>{function}</cyan>:<cyan>{line}</cyan> - <level>{message}</level>",
    level="DEBUG",
    colorize=True,
)

# 文件输出（按天轮转）
LOG_DIR = Path(__file__).resolve().parent.parent / "logs"
LOG_DIR.mkdir(exist_ok=True)
logger.add(
    LOG_DIR / "app_{time:YYYY-MM-DD}.log",
    format="{time:YYYY-MM-DD HH:mm:ss.SSS} | {level:5} | {name}:{function}:{line} - {message}",
    level="INFO",
    rotation="00:00",
    retention=30,
    encoding="utf-8",
)

__all__ = ["logger"]
