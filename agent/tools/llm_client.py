"""LLM 客户端配置模块（Bailian 专用稳定版）。"""

import asyncio
import atexit
import logging
import os
from typing import List, Optional, Type

import httpx
from dotenv import load_dotenv
from openai import AsyncOpenAI
from pydantic import BaseModel
from pydantic_ai import Agent
from pydantic_ai.models import get_user_agent
from pydantic_ai.models.openai import OpenAIChatModel
from pydantic_ai.providers.openai import OpenAIProvider

# 确保环境变量已加载
load_dotenv()

logger = logging.getLogger(__name__)

# 记录我们手动创建的 httpx AsyncClient，便于退出时统一关闭
_HTTP_CLIENTS: List[httpx.AsyncClient] = []


def get_model() -> OpenAIChatModel:
    """构建具备稳定连接策略的 Pydantic AI 模型实例。"""
    api_key = os.getenv("BAILIAN_API_KEY")
    if not api_key:
        raise ValueError(
            "BAILIAN_API_KEY environment variable is required. "
            "Please set it in your .env file."
        )

    base_url = os.getenv("BAILIAN_API_URL", "https://bailian.dev/v1")
    model_id = os.getenv("BAILIAN_MODEL_ID", "gemini-2.5-flash-nothinking")

    # Bailian 会在 1~2 秒内主动回收 keep-alive 连接，如果复用失效连接会直接被 RST，
    # 因此我们为每个 Agent 构建禁用 keep-alive 的 httpx 客户端，确保每次请求重新建连。
    http_client = _create_http_client()

    total_timeout = _get_float_env("LLM_TIMEOUT", 60.0)
    connect_timeout = _get_float_env("LLM_CONNECT_TIMEOUT", 10.0)
    client_timeout = httpx.Timeout(timeout=total_timeout, connect=connect_timeout)
    max_retries = _get_int_env("LLM_MAX_RETRIES", 3)

    openai_client = AsyncOpenAI(
        api_key=api_key,
        base_url=base_url,
        http_client=http_client,
        timeout=client_timeout,
        max_retries=max_retries,
    )

    provider = OpenAIProvider(openai_client=openai_client)
    return OpenAIChatModel(model_name=model_id, provider=provider)


def create_agent(
    output_type: Type[BaseModel],
    system_prompt: str,
    deps_type: Optional[Type] = None,
    retries: int = 3
) -> Agent:
    """
    创建 Pydantic AI Agent
    
    Args:
        output_type: 输出 Pydantic 模型类型
        system_prompt: 系统提示词
        deps_type: 依赖注入类型（可选）
        retries: 最大重试次数（默认 3）
    
    Returns:
        Agent 实例，配置了结构化输出和自动重试
        
    Example:
        >>> from agent.contracts.ae1 import AE1Output
        >>> agent = create_agent(
        ...     output_type=AE1Output,
        ...     system_prompt="You are AE1 analyst...",
        ...     retries=3
        ... )
        >>> result = agent.run_sync("Analyze this conversation...")
        >>> output: AE1Output = result.output
    """
    model_instance = get_model()

    return Agent(
        model=model_instance,
        output_type=output_type,
        system_prompt=system_prompt,
        deps_type=deps_type,
        retries=retries
    )


def _create_http_client() -> httpx.AsyncClient:
    """创建禁用 keep-alive 且带有限流和传输重试的 httpx 客户端。"""
    max_connections = max(1, _get_int_env("LLM_HTTP_MAX_CONNECTIONS", 10))
    transport_retries = max(0, _get_int_env("LLM_HTTP_TRANSPORT_RETRIES", 2))
    total_timeout = _get_float_env("LLM_TIMEOUT", 60.0)
    connect_timeout = _get_float_env("LLM_CONNECT_TIMEOUT", 10.0)

    limits = httpx.Limits(
        max_connections=max_connections,
        max_keepalive_connections=0,  # 禁用 keep-alive，避免复用已被 Bailian 主动关闭的连接
    )
    transport = httpx.AsyncHTTPTransport(retries=transport_retries)

    client = httpx.AsyncClient(
        timeout=httpx.Timeout(timeout=total_timeout, connect=connect_timeout),
        limits=limits,
        transport=transport,
        headers={
            "User-Agent": get_user_agent(),
            "Connection": "close",
        },
    )

    _HTTP_CLIENTS.append(client)
    logger.debug(
        "创建 httpx AsyncClient: max_conn=%s, retries=%s", max_connections, transport_retries
    )
    return client


def _get_int_env(name: str, default: int) -> int:
    value = os.getenv(name)
    if value is None:
        return default
    try:
        return int(value)
    except ValueError:
        logger.warning("环境变量 %s=%s 不是有效整数，使用默认值 %s", name, value, default)
        return default


def _get_float_env(name: str, default: float) -> float:
    value = os.getenv(name)
    if value is None:
        return default
    try:
        return float(value)
    except ValueError:
        logger.warning("环境变量 %s=%s 不是有效浮点数，使用默认值 %s", name, value, default)
        return default


@atexit.register
def _cleanup_http_clients() -> None:
    """在进程退出时关闭我们创建的所有 httpx 客户端。"""

    async def _close_all():
        for client in _HTTP_CLIENTS:
            if not client.is_closed:
                await client.aclose()

    if not _HTTP_CLIENTS:
        return

    try:
        asyncio.run(_close_all())
    except RuntimeError:
        # 如果当前仍有事件循环在运行，则创建新的 loop 完成清理
        loop = asyncio.new_event_loop()
        loop.run_until_complete(_close_all())
        loop.close()
