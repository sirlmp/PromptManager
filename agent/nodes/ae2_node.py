"""
AE2 节点：事实提取与用户档案构建

基于 Legacy AE2 方法论实现：
- 两阶段强制内在思考链审计法（在提示词中实现）
- 从对话中提取用户档案和交易事实
"""

import logging
from datetime import datetime
from typing import Dict, Any

from agent.state.types import SalesState
from agent.contracts.ae2 import AE2Output
from agent.runtime.structured_call import create_agent_for_node, run_structured_agent
from agent.promptkit.loader import PromptStore
from agent.nodes.utils import convert_messages_to_dicts
from agent.utils.logging import format_log, log_diag

logger = logging.getLogger(__name__)

# 全局 PromptStore 实例（复用）
_prompt_store = None


def get_prompt_store() -> PromptStore:
    """获取或创建 PromptStore 实例"""
    global _prompt_store
    if _prompt_store is None:
        _prompt_store = PromptStore()
    return _prompt_store


def ae2_node(state: SalesState) -> Dict[str, Any]:
    """
    AE2 节点：事实提取与用户档案构建
    
    执行流程：
    1. 准备输入变量
    2. 渲染提示词
    3. 调用 Pydantic AI Agent
    4. 更新状态
    
    Args:
        state: 销售对话状态
    
    Returns:
        状态更新字典
    """
    logger.info(format_log("AE2_START"))
    
    try:
        # 步骤 1：准备输入变量
        messages = state.get("messages", [])
        messages_dict = convert_messages_to_dicts(messages)
        latest_message = messages_dict[-1] if messages_dict else None
        
        variables = {
            "full_conversation_history": messages_dict,
            "latest_message": latest_message,
            "current_timestamp": state.get("current_timestamp", datetime.now().isoformat())
        }
        
        logger.debug(f"输入变量准备完成：{len(messages)} 条消息")
        
        # 步骤 2：渲染提示词
        prompt_store = get_prompt_store()
        role = state.get("role", "role0")
        
        try:
            prompt = prompt_store.render(
                node="ae2",
                role=role,
                variables=variables
            )
            logger.debug("提示词渲染完成")
        except Exception as e:
            logger.error(f"提示词渲染失败: {e}")
            # 降级策略：返回空档案
            return _fallback_response(f"提示词渲染失败: {e}")
        
        # 步骤 3：调用 Pydantic AI Agent
        try:
            agent_and_model = create_agent_for_node(
                node_name="ae2",
                output_model=AE2Output,
                system_prompt=prompt["system"],
                retries=3
            )
            
            # 构建用户提示词
            user_prompt = f"""请从以下对话中提取用户档案和交易事实：

最新消息：{latest_message}

完整对话历史：
{_format_conversation_history(messages_dict)}
"""
            
            output: AE2Output = run_structured_agent(agent_and_model, user_prompt)
            _log_profile_summary(output)
            
        except Exception as e:
            logger.error(f"AE2 Agent 调用失败: {e}")
            # 降级策略：返回空档案
            return _fallback_response(f"Agent 调用失败: {e}")
        
        # 步骤 4：更新状态
        return {
            "user_profile": output.user_profile.model_dump(),
            "transaction_facts": output.transaction_facts.model_dump()
        }
    
    except Exception as e:
        logger.error(f"AE2 节点执行失败: {e}", exc_info=True)
        return _fallback_response(f"节点执行失败: {e}")


def _format_conversation_history(messages: list) -> str:
    """格式化对话历史"""
    if not messages:
        return "（无对话历史）"
    
    formatted = []
    for i, msg in enumerate(messages, 1):
        role = msg.get("role", "unknown")
        content = msg.get("content", "")
        formatted.append(f"{i}. [{role}] {content}")
    
    return "\n".join(formatted)


def _fallback_response(error_msg: str) -> Dict[str, Any]:
    """降级响应：返回空档案"""
    logger.warning(f"使用降级响应: {error_msg}")
    
    from agent.contracts.ae2 import (
        UserProfile, PersonalMetrics, InteractionHistory,
        TransactionFacts, ShippingAddress
    )
    
    # 创建空档案
    empty_profile = UserProfile(
        personal_metrics=PersonalMetrics(),
        reported_problems=[],
        interaction_history=InteractionHistory()
    )
    
    empty_facts = TransactionFacts(
        selected_plan="NOT_CAPTURED",
        confirmed_price=0,
        shipping_address=ShippingAddress()
    )
    
    return {
        "user_profile": empty_profile.model_dump(),
        "transaction_facts": empty_facts.model_dump()
    }


def _log_profile_summary(output: AE2Output) -> None:
    profile = output.user_profile.model_dump()
    txn = output.transaction_facts.model_dump()
    metrics = profile.get("personal_metrics", {})
    reported = profile.get("reported_problems", [])
    interaction = profile.get("interaction_history", {})
    shipping = txn.get("shipping_address", {})
    address_ready = shipping.get("full_address") not in {None, "", "NOT_CAPTURED"}
    logger.info(
        format_log(
            "AE2_PROFILE",
            problems=",".join(reported) if reported else "none",
            age=metrics.get("age", 0) or 0,
            duration_min=metrics.get("duration_minutes", 0) or 0,
            size_cm=metrics.get("size_cm", 0) or 0,
            plan=txn.get("selected_plan", "NOT_CAPTURED"),
            price=txn.get("confirmed_price", 0),
            address=address_ready
        )
    )
    log_diag(
        logger,
        format_log(
            "AE2_INTERACTIONS",
            objections=",".join(interaction.get("objections_raised", [])) or "none",
            questions=",".join(interaction.get("questions_asked", [])) or "none"
        )
    )
