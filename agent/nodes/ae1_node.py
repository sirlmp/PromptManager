"""
AE1 节点：意图识别与信号检测

基于 Legacy AE1 方法论实现：
- 步骤 0：新用户检查（强制返回 ACT_CONSULT_FLOW_START）
- 步骤 1-2：准备输入变量
- 步骤 3：渲染提示词
- 步骤 4：调用 Pydantic AI Agent
- 步骤 5：更新状态
"""

import logging
from datetime import datetime
from typing import Dict, Any

from agent.state.types import SalesState
from agent.contracts.ae1 import AE1Output, PrimarySignal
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


def ae1_node(state: SalesState) -> Dict[str, Any]:
    """
    AE1 节点：意图识别与信号检测
    
    执行流程：
    1. 新用户检查（步骤 0）
    2. 准备输入变量
    3. 渲染提示词
    4. 调用 Pydantic AI Agent
    5. 更新状态
    
    Args:
        state: 销售对话状态
    
    Returns:
        状态更新字典
    """
    logger.info(format_log("AE1_START", fresh=state.get("is_fresh_user")))
    
    try:
        # 步骤 0：新用户检查
        if state.get("is_fresh_user"):
            logger.info(format_log("AE1_BOOTSTRAP", reason="fresh_user"))
            return {
                "intent": "ACT_CONSULT_FLOW_START",
                "signals": {
                    "primary_signal": {
                        "type": "USER_INTENT",
                        "id": "ACT_CONSULT_FLOW_START",
                        "priority": "HIGH",
                        "description": "用户发起首次对话",
                        "is_emergent": False
                    },
                    "is_repetitive_signal": False,
                    "basis_for_judgment": "is_fresh_user=True，强制设定开场信号"
                },
                "ae1_emergent_signals": []
            }
        
        # 步骤 1-2：准备输入变量
        messages = state.get("messages", [])
        # 转换消息为字典格式
        messages_dict = convert_messages_to_dicts(messages)
        latest_message = messages_dict[-1] if messages_dict else None
        
        variables = {
            "is_fresh_user": state.get("is_fresh_user", False),
            "full_conversation_history": messages_dict,
            "latest_message": latest_message,
            "current_timestamp": state.get("current_timestamp", datetime.now().isoformat())
        }
        
        logger.debug(f"输入变量准备完成：{len(messages)} 条消息")
        
        # 步骤 3：渲染提示词
        prompt_store = get_prompt_store()
        role = state.get("role", "role0")
        
        try:
            prompt = prompt_store.render(
                node="ae1",
                role=role,
                variables=variables
            )
            logger.debug("提示词渲染完成")
        except Exception as e:
            logger.error(f"提示词渲染失败: {e}")
            # 降级策略：返回默认信号
            return _fallback_response(f"提示词渲染失败: {e}")
        
        # 步骤 4：调用 Pydantic AI Agent
        try:
            agent_and_model = create_agent_for_node(
                node_name="ae1",
                output_model=AE1Output,
                system_prompt=prompt["system"],
                retries=3
            )
            
            # 构建用户提示词
            user_prompt = f"""请分析以下对话并识别用户意图：

最新消息：{latest_message}

完整对话历史：
{_format_conversation_history(messages_dict)}

当前时间：{variables['current_timestamp']}
"""
            
            output: AE1Output = run_structured_agent(agent_and_model, user_prompt)
            logger.info(
                format_log(
                    "AE1_SIGNAL",
                    type=output.primary_signal.type,
                    id=output.primary_signal.id,
                    priority=output.primary_signal.priority,
                    emergent=output.primary_signal.is_emergent,
                    repeat=output.is_repetitive_signal
                )
            )
            log_diag(
                logger,
                f"AE1_BASIS | {output.basis_for_judgment}"
            )
            
        except Exception as e:
            logger.error(f"AE1 Agent 调用失败: {e}")
            # 降级策略：返回默认信号
            return _fallback_response(f"Agent 调用失败: {e}")
        
        # 步骤 5：更新状态
        return {
            "intent": output.primary_signal.id,
            "signals": output.model_dump(),
            "ae1_emergent_signals": (
                [output.primary_signal.model_dump()]
                if output.primary_signal.is_emergent
                else []
            )
        }
    
    except Exception as e:
        logger.error(f"AE1 节点执行失败: {e}", exc_info=True)
        return _fallback_response(f"节点执行失败: {e}")


def _format_conversation_history(messages: list) -> str:
    """格式化对话历史"""
    if not messages:
        return "（无对话历史）"
    
    formatted = []
    for i, msg in enumerate(messages[-10:], 1):  # 只取最近10条
        role = msg.get("role", "unknown")
        content = msg.get("content", "")
        formatted.append(f"{i}. [{role}] {content}")
    
    return "\n".join(formatted)


def _fallback_response(error_msg: str) -> Dict[str, Any]:
    """降级响应"""
    logger.warning(f"使用降级响应: {error_msg}")
    return {
        "intent": "ACT_SUPPORT_SIGNAL_GENERIC",
        "signals": {
            "primary_signal": {
                "type": "SYSTEM_EVENT",
                "id": "ACT_SUPPORT_SIGNAL_GENERIC",
                "priority": "MEDIUM",
                "description": "系统降级：使用通用支持信号",
                "is_emergent": False
            },
            "is_repetitive_signal": False,
            "basis_for_judgment": f"降级原因：{error_msg}"
        },
        "ae1_emergent_signals": []
    }
