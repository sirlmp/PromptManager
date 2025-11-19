"""
Pydantic AI 结构化输出机制

提供统一的结构化输出调用接口，使用文本输出 + JSON 解析模式。
这种方式兼容不支持复杂 JSON Schema 的 API（如某些 Gemini API）。
在无法访问远程 LLM 时，可切换至 Mock 输出，以保证开发态可运行。
"""

import logging
import json
import os
import re
import time
from datetime import datetime
from typing import Type, Optional, Any
from pydantic import BaseModel
from pydantic_ai import Agent
from agent.tools.llm_client import get_model
from agent.utils.logging import format_log, log_diag

logger = logging.getLogger(__name__)


def create_agent_for_node(
    node_name: str,
    output_model: Type[BaseModel],
    system_prompt: str,
    deps_type: Optional[Type] = None,
    retries: int = 3
) -> tuple[Optional[Agent], Type[BaseModel]]:
    """
    为节点创建 Pydantic AI Agent
    
    使用文本输出模式 + JSON 解析，以兼容不支持复杂 JSON Schema 的 API。
    
    Args:
        node_name: 节点名称（用于日志）
        output_model: 输出 Pydantic 模型类型
        system_prompt: 系统提示词
        deps_type: 依赖注入类型（可选）
        retries: 最大重试次数
    
    Returns:
        (Agent 实例, 输出模型类型)
        
    Example:
        >>> from agent.contracts.ae1 import AE1Output
        >>> agent, model = create_agent_for_node(
        ...     node_name="ae1",
        ...     output_model=AE1Output,
        ...     system_prompt="You are AE1 analyst...",
        ...     retries=3
        ... )
    """
    if _is_mock_mode():
        logger.info(
            "Mock LLM 模式启用，节点 %s 使用离线占位输出",
            node_name
        )
        return None, output_model

    model = get_model()
    
    log_diag(
        logger,
        format_log(
            "agent_init",
            node=node_name,
            model=model,
            retries=retries,
            prompt_chars=len(system_prompt)
        )
    )
    
    # 获取 JSON Schema 用于提示词
    schema = output_model.model_json_schema()
    schema_size = len(json.dumps(schema))
    log_diag(
        logger,
        format_log(
            "agent_schema",
            node=node_name,
            bytes=schema_size
        )
    )
    
    # 增强系统提示词，要求返回 JSON
    enhanced_prompt = f"""{system_prompt}

## 输出格式要求

你必须返回一个有效的 JSON 对象，严格遵循以下 JSON Schema：

```json
{schema}
```

**重要规则**：
1. 只返回 JSON 对象，不要包含任何其他文本
2. 不要使用 markdown 代码块（不要用 ```json）
3. 确保所有必填字段都存在
4. 确保数据类型正确
5. 确保 JSON 格式有效（可解析）
"""
    
    final_prompt_size = len(enhanced_prompt)
    log_diag(
        logger,
        format_log(
            "agent_prompt",
            node=node_name,
            chars=final_prompt_size
        )
    )
    
    # 使用文本输出模式（不使用结构化输出）
    agent = Agent(
        model=model,
        system_prompt=enhanced_prompt,
        deps_type=deps_type,
        retries=retries
    )
    
    log_diag(logger, format_log("agent_ready", node=node_name))
    return agent, output_model


def run_structured_agent(
    agent_and_model: tuple[Optional[Agent], Type[BaseModel]],
    user_prompt: str,
    deps: Optional[Any] = None
) -> BaseModel:
    """
    运行 Agent 并返回结构化输出

    使用文本输出 + JSON 解析模式，兼容不支持复杂 JSON Schema 的 API。

    Args:
        agent_and_model: (Agent 实例, 输出模型类型) 元组
        user_prompt: 用户提示词
        deps: 依赖注入对象（可选）

    Returns:
        已校验的 Pydantic 对象

    Raises:
        Exception: LLM 调用失败或 Pydantic 校验失败

    Example:
        >>> agent, model = create_agent_for_node(...)
        >>> result = run_structured_agent((agent, model), "Analyze...")
        >>> output: AE1Output = result
        >>> print(output.primary_signal.id)
    """
    agent, output_model = agent_and_model

    if agent is None or _is_mock_mode():
        logger.debug(
            "使用 Mock 输出，模型=%s",
            output_model.__name__
        )
        return _generate_mock_output(output_model, user_prompt)

    max_network_retries = max(0, _get_int_env("STRUCTURED_CALL_NETWORK_RETRIES", 2))
    base_retry_delay = max(0.1, _get_float_env("STRUCTURED_CALL_RETRY_BASE_DELAY", 1.0))
    max_retry_delay = max(base_retry_delay, _get_float_env("STRUCTURED_CALL_RETRY_MAX_DELAY", 8.0))
    max_attempts = 1 + max_network_retries

    attempt = 0
    while attempt < max_attempts:
        attempt += 1

        try:
            # 运行 Agent（文本输出）
            import threading
            
            start_time = time.time()
            thread_id = threading.current_thread().ident
            log_diag(
                logger,
                format_log(
                    "llm_attempt_start",
                    model=output_model.__name__,
                    prompt_chars=len(user_prompt),
                    thread_id=thread_id,
                    attempt=f"{attempt}/{max_attempts}"
                )
            )

            # 检测是否在异步事件循环中
            import asyncio
            try:
                loop = asyncio.get_running_loop()
                loop_id = id(loop)
                log_diag(
                    logger,
                    format_log(
                        "event_loop_detected",
                        loop_id=loop_id,
                        model=output_model.__name__
                    )
                )
                import concurrent.futures
                
                def _run_in_thread():
                    """在独立线程中运行同步调用，避免事件循环冲突"""
                    thread_start = time.time()
                    inner_thread_id = threading.current_thread().ident
                    
                    log_diag(
                        logger,
                        format_log(
                            "thread_pool_start",
                            inner_thread_id=inner_thread_id,
                            model=output_model.__name__
                        )
                    )
                    
                    try:
                        # 在新线程中，没有事件循环，可以安全使用 run_sync
                        log_diag(
                            logger,
                            format_log("run_sync", model=output_model.__name__)
                        )
                        result = agent.run_sync(user_prompt, deps=deps)
                        
                        thread_elapsed = time.time() - thread_start
                        log_diag(
                            logger,
                            format_log(
                                "thread_pool_success",
                                elapsed=f"{thread_elapsed:.2f}s",
                                model=output_model.__name__
                            )
                        )
                        return result
                        
                    except Exception as e:
                        thread_elapsed = time.time() - thread_start
                        error_type = type(e).__name__
                        error_msg = str(e)
                        
                        logger.warning(
                            format_log(
                                "llm_thread_fail",
                                model=output_model.__name__,
                                elapsed=f"{thread_elapsed:.2f}s",
                                error=error_type,
                                detail=_shorten(error_msg)
                            )
                        )
                        
                        # 检查是否是特定的网络错误
                        if "Connection" in error_msg or "connection" in error_msg:
                            log_diag(
                                logger,
                                format_log(
                                    "network_error_detail",
                                    error=error_msg
                                )
                            )
                        
                        raise
                
                # 使用线程池执行，增加超时保护
                log_diag(logger, format_log("thread_pool_submit", timeout="90s"))
                
                with concurrent.futures.ThreadPoolExecutor(max_workers=1) as executor:
                    future = executor.submit(_run_in_thread)
                    try:
                        result = future.result(timeout=90)  # 90秒超时
                        
                        total_elapsed = time.time() - start_time
                        logger.info(
                            format_log(
                                "llm_success",
                                model=output_model.__name__,
                                attempt=f"{attempt}/{max_attempts}",
                                elapsed=f"{total_elapsed:.2f}s"
                            )
                        )
                        
                    except concurrent.futures.TimeoutError:
                        total_elapsed = time.time() - start_time
                        logger.error(
                            format_log(
                                "llm_timeout",
                                model=output_model.__name__,
                                limit="90s",
                                elapsed=f"{total_elapsed:.2f}s"
                            )
                        )
                        raise TimeoutError("LLM 调用超时")
                    
            except RuntimeError:
                # 没有运行中的事件循环，直接使用同步调用
                log_diag(
                    logger,
                    format_log(
                        "sync_execution",
                        model=output_model.__name__
                    )
                )
                
                result = agent.run_sync(user_prompt, deps=deps)
                
                total_elapsed = time.time() - start_time
                logger.info(
                    format_log(
                        "llm_success",
                        model=output_model.__name__,
                        attempt=f"{attempt}/{max_attempts}",
                        elapsed=f"{total_elapsed:.2f}s"
                    )
                )
            
            # 记录 token 消耗
            usage = result.usage()
            log_diag(
                logger,
                format_log(
                    "llm_usage",
                    input_tokens=usage.input_tokens,
                    output_tokens=usage.output_tokens,
                    requests=usage.requests
                )
            )
            
            # 获取文本输出
            text_output = result.output
            logger.debug(f"Raw output: {text_output[:200]}...")
            
            # 清理输出（移除可能的 markdown 代码块和额外文本）
            import re
            import json
            
            cleaned = text_output.strip()
            cleaned = re.sub(r'```json\s*|\s*```', '', cleaned)
            json_match = re.search(r'\{.*\}', cleaned, re.DOTALL)
            if json_match:
                cleaned = json_match.group(0)
            cleaned = cleaned.strip()
            
            # 解析 JSON
            try:
                data = json.loads(cleaned)
            except json.JSONDecodeError as e:
                logger.error(
                    format_log(
                        "json_parse_fail",
                        model=output_model.__name__,
                        error=str(e)
                    )
                )
                log_diag(logger, f"RAW:{text_output[:500]}")
                log_diag(logger, f"CLEAN:{cleaned[:500]}")
                raise ValueError(f"模型返回的不是有效的 JSON: {e}")
            
            # 使用 Pydantic 校验
            validated_output = output_model.model_validate(data)
            logger.debug(f"Successfully validated output as {output_model.__name__}")
            
            return validated_output
            
        except Exception as e:
            attempt_elapsed = time.time() - start_time
            error_type = type(e).__name__
            error_msg = str(e)
            logger.warning(
                format_log(
                    "llm_error",
                    model=output_model.__name__,
                    attempt=f"{attempt}/{max_attempts}",
                    elapsed=f"{attempt_elapsed:.2f}s",
                    error=error_type,
                    detail=_shorten(error_msg)
                )
            )
            
            # 检查错误类型
            is_connection_error = _should_use_mock_on_error(e)
            
            log_diag(
                logger,
                format_log(
                    "error_classification",
                    network=is_connection_error,
                    error=error_type,
                    attempt=f"{attempt}/{max_attempts}"
                )
            )
            
            if is_connection_error and attempt < max_attempts:
                wait_seconds = _calculate_retry_delay(attempt, base_retry_delay, max_retry_delay)
                logger.warning(
                    format_log(
                        "llm_retry",
                        model=output_model.__name__,
                        attempt=f"{attempt}/{max_attempts}",
                        wait=f"{wait_seconds:.2f}s",
                        reason=error_type
                    )
                )
                time.sleep(wait_seconds)
                continue
            
            if is_connection_error:
                logger.warning(
                    format_log(
                        "llm_mock_fallback",
                        model=output_model.__name__,
                        attempts=attempt,
                        reason=error_type
                    )
                )
                return _generate_mock_output(output_model, user_prompt)

            logger.error(
                format_log(
                    "llm_unrecoverable",
                    model=output_model.__name__,
                    error=error_type
                ),
                exc_info=True
            )
            raise


# 向后兼容的别名（如果需要）
def generate_structured_data(
    system_prompt: str,
    user_prompt: str,
    output_model: Type[BaseModel],
    node_name: str = "unknown",
    retries: int = 3
) -> BaseModel:
    """
    生成结构化数据（向后兼容接口）
    
    这是一个便捷函数，内部创建 Agent 并运行。
    对于需要复用 Agent 的场景，建议直接使用 create_agent_for_node + run_structured_agent。
    
    Args:
        system_prompt: 系统提示词
        user_prompt: 用户提示词
        output_model: 输出 Pydantic 模型类型
        node_name: 节点名称（用于日志）
        retries: 最大重试次数
    
    Returns:
        已校验的 Pydantic 对象
    """
    agent_and_model = create_agent_for_node(
        node_name=node_name,
        output_model=output_model,
        system_prompt=system_prompt,
        retries=retries
    )
    
    return run_structured_agent(agent_and_model, user_prompt)


def _is_mock_mode() -> bool:
    """
    判断是否启用 Mock LLM 模式
    
    当环境变量 LLM_MODE=mock/offline/local，或 USE_MOCK_LLM=true 时生效。
    """
    mode = os.getenv("LLM_MODE", "").strip().lower()
    if mode in {"mock", "offline", "local"}:
        return True
    
    fallback = os.getenv("USE_MOCK_LLM", "").strip().lower()
    return fallback in {"1", "true", "yes", "on"}


def _should_use_mock_on_error(exc: Exception) -> bool:
    """判断异常是否适合降级为 Mock 输出"""
    message = str(exc).lower()
    error_type = type(exc).__name__
    
    keywords = [
        "connection error",
        "connecterror",
        "timed out",
        "name or service not known",
        "nodename nor servname",
        "connection refused",
        "network",
        "unreachable"
    ]
    
    matched_keywords = [kw for kw in keywords if kw in message]
    
    log_diag(
        logger,
        format_log(
            "mock_error_scan",
            error=error_type,
            keywords="|".join(matched_keywords),
            prefix=message[:100]
        )
    )
    
    return len(matched_keywords) > 0


def _shorten(text: str, limit: int = 120) -> str:
    if not text:
        return ""
    normalized = " ".join(text.split())
    return normalized[:limit] + ("..." if len(normalized) > limit else "")


def _get_int_env(var_name: str, default: int) -> int:
    """安全读取整型环境变量，异常时退回默认值"""
    value = os.getenv(var_name)
    if value is None:
        return default
    try:
        return int(value)
    except ValueError:
        logger.warning(
            f"环境变量 {var_name}={value} 不是有效整数，使用默认值 {default}"
        )
        return default


def _get_float_env(var_name: str, default: float) -> float:
    """安全读取浮点环境变量，异常时退回默认值"""
    value = os.getenv(var_name)
    if value is None:
        return default
    try:
        return float(value)
    except ValueError:
        logger.warning(
            f"环境变量 {var_name}={value} 不是有效浮点数，使用默认值 {default}"
        )
        return default


def _calculate_retry_delay(attempt_index: int, base_delay: float, max_delay: float) -> float:
    """指数退避，attempt_index 从 1 开始"""
    delay = base_delay * (2 ** (attempt_index - 1))
    return min(delay, max_delay)


def _excerpt(text: str, limit: int = 140) -> str:
    """提取简短片段用于 Mock 输出"""
    if not text:
        return ""
    normalized = " ".join(text.split())
    return normalized[:limit] + ("..." if len(normalized) > limit else "")


def _generate_mock_output(
    output_model: Type[BaseModel],
    user_prompt: str
) -> BaseModel:
    """
    根据输出模型生成离线 Mock 数据，保证结构化契约不被破坏
    """
    snippet = _excerpt(user_prompt)
    now = datetime.now().isoformat()
    model_name = output_model.__name__
    
    if model_name == "AE1Output":
        payload = {
            "primary_signal": {
                "type": "USER_INTENT",
                "id": "ACT_DISCOVERY_GENERIC_INFO",
                "priority": "MEDIUM",
                "description": (
                    f"离线模式：根据输入片段 '{snippet}' "
                    "生成的示例信号"
                ),
                "is_emergent": False
            },
            "is_repetitive_signal": False,
            "basis_for_judgment": (
                f"Mock LLM 基于最近输入（{snippet or '空输入'}）"
                "提供稳定信号。"
            )
        }
    elif model_name == "AE2Output":
        payload = {
            "user_profile": {
                "personal_metrics": {
                    "age": 0,
                    "duration_minutes": 0,
                    "size_cm": 0,
                    "hardness_level": 0,
                    "ideal_size_cm": 0,
                    "erectile_dysfunction_duration_months": 0,
                    "has_morning_erection": "NOT_CAPTURED",
                    "past_medication_used": "NOT_CAPTURED",
                    "chronic_diseases": "NOT_CAPTURED",
                    "masturbation_frequency": "NOT_CAPTURED"
                },
                "reported_problems": [],
                "interaction_history": {
                    "objections_raised": [],
                    "questions_asked": (
                        [f"Resumen del usuario: {snippet}"]
                        if snippet else []
                    )
                }
            },
            "transaction_facts": {
                "selected_plan": "NOT_CAPTURED",
                "confirmed_price": 0,
                "shipping_address": {
                    "full_address": "NOT_CAPTURED",
                    "recipient_name": "NOT_CAPTURED",
                    "phone_number": "NOT_CAPTURED"
                }
            }
        }
    elif model_name == "AE3Output":
        payload = {
            "ae3_sales_process_snapshot": {
                "process_gps": {
                    "stage_id": "STAGE_DISCOVERY",
                    "phase_id": "PHASE_QUALIFY",
                    "milestone_context": {
                        "last_achieved_milestone_id": "MS_INITIAL_CONTACT",
                        "time_since_last_milestone_hours": 1
                    }
                },
                "state_assessment": {
                    "current_state_summary": (
                        f"离线评估结果：{snippet or '暂无用户上下文'}"
                    ),
                    "state_tags": ["OFFLINE_MODE"],
                    "key_metrics": {
                        "time_in_current_phase_hours": 1,
                        "user_response_latency_trend": "STABLE"
                    }
                },
                "tactical_opportunities": {
                    "recommended_campaigns": ["CPN_OFFLINE_SUPPORT"],
                    "next_logical_milestone": "MS_DISCOVERY_DEEPDIVE",
                    "decision_support_notes_for_sc": (
                        "Mock LLM：保持流程连贯，待接入真实模型后替换。"
                    )
                },
                "context_insight": {
                    "context_package_id": "CTX_OFFLINE_DEFAULT",
                    "user_emotional_state": "NEUTRAL",
                    "trust_indicator": "MEDIUM",
                    "urgency_indicator": "LOW",
                    "confidence_score": 0.5
                }
            },
            "context_package_id": "CTX_OFFLINE_DEFAULT"
        }
    elif model_name == "SCOutput":
        payload = {
            "response_type": "COMMAND_DISPATCH",
            "command_for_de": {
                "dip_chain_to_execute": ["DIP_CONSULT_GREET_AND_FRAME"],
                "holistic_turn_objective": (
                    "在离线模式下维持演示用对话环节。"
                )
            },
            "command_for_media_handler": None,
            "command_for_system": {
                "ms_update_this_turn": [],
                "system_requests": [],
                "schedule_event": None
            }
        }
    elif model_name == "DEOutput":
        payload = {
            "content_foreign": [
                "Hola, estoy operando en modo demostración sin conexión.",
                (
                    "Resumen rápido: "
                    f"{snippet or 'no se recibió un mensaje específico'}."
                )
            ]
        }
    else:
        raise RuntimeError(
            f"Mock LLM 输出未实现：{model_name}. "
            "请为该输出模型补充占位数据。"
        )
    
    logger.debug(
        "生成 Mock 输出：model=%s, timestamp=%s",
        model_name,
        now
    )
    return output_model.model_validate(payload)
