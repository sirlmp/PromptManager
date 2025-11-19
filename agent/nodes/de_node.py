"""
DE 节点：对话演绎引擎

基于 Legacy DE 方法论实现：
- 步骤 0：静默检查
- 步骤 1：消费对话历史
- 步骤 2：消费上游输入（SC 指令、用户档案、情境标签）
- 步骤 3：演绎 DIP 链（Top-N 注入 + 情境感知演绎）
- 步骤 4：构建回应
- 步骤 5：格式化输出
"""

import logging
from datetime import datetime
from typing import Dict, Any

from agent.state.types import SalesState
from agent.contracts.de import DEOutput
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


def de_node(state: SalesState) -> Dict[str, Any]:
    """
    DE 节点：对话演绎引擎
    
    执行流程：
    1. 静默检查
    2. 准备输入变量（包含 Top-N 过滤的 DIPs）
    3. 渲染提示词（PromptStore 内部会进行 Top-N 过滤）
    4. 调用 Pydantic AI Agent
    5. 更新状态
    
    Args:
        state: 销售对话状态
    
    Returns:
        状态更新字典
    """
    logger.info(format_log("DE_START"))
    
    try:
        # 步骤 0：静默检查
        strategy = state.get("strategy", {})
        if strategy.get("response_type") == "SILENT_RESPONSE":
            logger.info(format_log("DE_SKIP", reason="silent_response"))
            return {
                "content_foreign": [],
                "reply": "",
                "de_emergent_scaffold": None
            }
        
        # 步骤 1-2：准备输入变量
        messages = state.get("messages", [])
        messages_dict = convert_messages_to_dicts(messages)
        latest_message = messages_dict[-1] if messages_dict else None
        
        # 提取 SC 指令
        command_for_de = strategy.get("command_for_de", {})
        if not command_for_de:
            logger.warning("SC 未提供 command_for_de，使用空指令")
            command_for_de = {
                "dip_chain_to_execute": [],
                "holistic_turn_objective": "无明确目标"
            }
        
        # 提取用户档案和情境标签
        context_snapshot = state.get("context_snapshot", {})
        context_insight = context_snapshot.get("context_insight", {})
        
        variables = {
            "full_conversation_history": messages,
            "latest_message": latest_message,
            "current_timestamp": state.get("current_timestamp", datetime.now().isoformat()),
            "command_for_de": command_for_de,
            "ae2_contextual_dossier": {
                "user_profile": state.get("user_profile", {}),
                "transaction_facts": state.get("transaction_facts", {})
            },
            "context_package_id": state.get("context_package_id", "CP_STANDARD"),
            "user_emotional_state": context_insight.get("user_emotional_state", "NEUTRAL"),
            "trust_indicator": context_insight.get("trust_indicator", "MEDIUM"),
            "urgency_indicator": context_insight.get("urgency_indicator", "MEDIUM")
        }
        
        logger.debug(
            f"输入变量准备完成：DIP链={command_for_de.get('dip_chain_to_execute', [])}, "
            f"情境包={variables['context_package_id']}"
        )
        
        # 步骤 3：渲染提示词（PromptStore 内部会进行 Top-N 过滤）
        prompt_store = get_prompt_store()
        role = state.get("role", "role0")
        
        try:
            prompt = prompt_store.render(
                node="de",
                role=role,
                variables=variables
            )
            logger.debug("提示词渲染完成（已应用 Top-N 过滤）")
        except Exception as e:
            logger.error(f"提示词渲染失败: {e}")
            # 降级策略：返回通用回复
            return _fallback_response(f"提示词渲染失败: {e}")
        
        # 步骤 4：调用 Pydantic AI Agent
        try:
            agent_and_model = create_agent_for_node(
                node_name="de",
                output_model=DEOutput,
                system_prompt=prompt["system"],
                retries=3
            )
            
            # 构建用户提示词
            user_prompt = f"""请基于以下指令演绎对话：

SC 指令：
- DIP 链：{command_for_de.get('dip_chain_to_execute', [])}
- 战略目标：{command_for_de.get('holistic_turn_objective', '')}

用户档案：
{_format_dict(variables['ae2_contextual_dossier'])}

情境标签：
- 情境包：{variables['context_package_id']}
- 情绪状态：{variables['user_emotional_state']}
- 信任度：{variables['trust_indicator']}
- 紧迫度：{variables['urgency_indicator']}

完整对话历史：
{_format_conversation_history(messages_dict)}

最新消息：{latest_message}
"""
            
            output: DEOutput = run_structured_agent(agent_and_model, user_prompt)
            _log_de_output(output)
            
        except Exception as e:
            logger.error(f"DE Agent 调用失败: {e}")
            # 降级策略：返回通用回复
            return _fallback_response(f"Agent 调用失败: {e}")
        
        # 步骤 5：更新状态
        return {
            "content_foreign": output.content_foreign,
            "reply": "\n\n".join(output.content_foreign),
            "de_emergent_scaffold": None  # 涌现 DIP 脚手架（暂未实现）
        }
    
    except Exception as e:
        logger.error(f"DE 节点执行失败: {e}", exc_info=True)
        return _fallback_response(f"节点执行失败: {e}")


def _format_conversation_history(messages: list) -> str:
    """格式化对话历史"""
    if not messages:
        return "（无对话历史）"
    
    formatted = []
    for i, msg in enumerate(messages[-5:], 1):  # 只取最近5条
        role = msg.get("role", "unknown")
        content = msg.get("content", "")
        formatted.append(f"{i}. [{role}] {content}")
    
    return "\n".join(formatted)


def _format_dict(data: dict) -> str:
    """格式化字典为可读字符串"""
    if not data:
        return "（无数据）"
    
    import json
    try:
        return json.dumps(data, ensure_ascii=False, indent=2)
    except:
        return str(data)


def _fallback_response(error_msg: str) -> Dict[str, Any]:
    """降级响应：返回通用回复"""
    logger.warning(f"使用降级响应: {error_msg}")
    
    return {
        "content_foreign": [
            "Disculpa, estoy teniendo problemas técnicos en este momento.",
            "¿Podrías repetir tu mensaje?"
        ],
        "reply": "Disculpa, estoy teniendo problemas técnicos en este momento.\n\n¿Podrías repetir tu mensaje?",
        "de_emergent_scaffold": None
    }


def _log_de_output(output: DEOutput) -> None:
    message_count = len(output.content_foreign)
    preview = output.content_foreign[-1][:80] if output.content_foreign else ""
    logger.info(
        format_log(
            "DE_OUTPUT",
            messages=message_count,
            last_preview=preview
        )
    )
    if message_count:
        log_diag(
            logger,
            "\n".join(output.content_foreign)
        )
