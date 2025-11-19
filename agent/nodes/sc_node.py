"""
SC 节点：策略选择与指令下达

基于 Legacy SC 方法论实现：
- 步骤 0：直接解读对话历史
- 步骤 1：情报融合与交叉验证
- 步骤 2：战略目标设定
- 步骤 3：Playbook 匹配与 Chain 选择（含反重复检测）
- 步骤 5：里程碑裁决与指令下达
"""

import logging
from datetime import datetime
from typing import Dict, Any

from agent.state.types import SalesState
from agent.contracts.sc import SCOutput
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


def sc_node(state: SalesState) -> Dict[str, Any]:
    """
    SC 节点：策略选择与指令下达
    
    执行流程：
    1. 准备输入变量（包含 AE1/AE2/AE3 输出和执行历史）
    2. 渲染提示词
    3. 调用 Pydantic AI Agent
    4. 提取当前 DIP 链并记录到执行历史
    5. 更新状态
    
    Args:
        state: 销售对话状态
    
    Returns:
        状态更新字典
    """
    role = state.get("role", "role0")
    logger.info(format_log("SC_START", role=role))
    
    try:
        # 步骤 1：准备输入变量
        messages = state.get("messages", [])
        messages_dict = convert_messages_to_dicts(messages)
        latest_message = messages_dict[-1] if messages_dict else None
        
        # 构建 AE 输出包
        ae1_intelligence_package = state.get("signals", {})
        ae2_contextual_dossier = {
            "user_profile": state.get("user_profile", {}),
            "transaction_facts": state.get("transaction_facts", {})
        }
        ae3_sales_process_snapshot = state.get("context_snapshot", {})
        
        variables = {
            "full_conversation_history": messages_dict,
            "latest_message": latest_message,
            "ae1_intelligence_package": ae1_intelligence_package,
            "ae2_contextual_dossier": ae2_contextual_dossier,
            "ae3_sales_process_snapshot": ae3_sales_process_snapshot,
            "current_timestamp": state.get("current_timestamp", datetime.now().isoformat()),
            "dip_execution_history": state.get("dip_execution_history", [])
        }
        
        logger.debug(
            f"输入变量准备完成：{len(messages)} 条消息, "
            f"{len(variables['dip_execution_history'])} 条执行历史"
        )
        
        # 步骤 2：渲染提示词
        prompt_store = get_prompt_store()
        
        try:
            prompt = prompt_store.render(
                node="sc",
                role=role,
                variables=variables
            )
            logger.debug("提示词渲染完成")
        except Exception as e:
            logger.error(f"提示词渲染失败: {e}")
            # 降级策略：返回静默响应
            return _fallback_response(f"提示词渲染失败: {e}")
        
        # 步骤 3：调用 Pydantic AI Agent
        try:
            agent_and_model = create_agent_for_node(
                node_name="sc",
                output_model=SCOutput,
                system_prompt=prompt["system"],
                retries=3
            )
            
            # 构建用户提示词
            user_prompt = f"""请基于以下情报选择战术策略：

AE1 情报包：
{_format_dict(ae1_intelligence_package)}

AE2 情境档案：
{_format_dict(ae2_contextual_dossier)}

AE3 流程快照：
{_format_dict(ae3_sales_process_snapshot)}

完整对话历史：
{_format_conversation_history(messages_dict)}

DIP 执行历史（最近 {len(variables['dip_execution_history'])} 轮）：
{_format_execution_history(variables['dip_execution_history'])}

当前时间：{variables['current_timestamp']}
"""
            
            output: SCOutput = run_structured_agent(agent_and_model, user_prompt)
            _log_sc_summary(output)
            
        except Exception as e:
            logger.error(f"SC Agent 调用失败: {e}")
            # 降级策略：返回静默响应
            return _fallback_response(f"Agent 调用失败: {e}")
        
        # 步骤 4：提取当前 DIP 链（用于记录到执行历史）
        execution_record = None
        if output.response_type == "COMMAND_DISPATCH" and output.command_for_de:
            current_dips = output.command_for_de.dip_chain_to_execute
            execution_record = {
                "turn_id": len(messages),
                "timestamp": state.get("current_timestamp"),
                "executed_dips": current_dips,
                "holistic_objective": output.command_for_de.holistic_turn_objective
            }
            logger.debug(f"记录 DIP 执行：{current_dips}")
        
        # 步骤 5：更新状态
        return {
            "strategy": output.model_dump(),
            "sc_emergent_plan": (
                output.command_for_de.model_dump()
                if output.response_type == "COMMAND_DISPATCH" and output.command_for_de
                else None
            ),
            "dip_execution_history": (
                [execution_record] if execution_record else []
            )
        }
    
    except Exception as e:
        logger.error(f"SC 节点执行失败: {e}", exc_info=True)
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


def _format_execution_history(history: list) -> str:
    """格式化执行历史"""
    if not history:
        return "（无执行历史）"
    
    formatted = []
    for i, record in enumerate(history[-3:], 1):  # 只取最近3轮
        turn_id = record.get("turn_id", "?")
        dips = record.get("executed_dips", [])
        objective = record.get("holistic_objective", "")
        formatted.append(
            f"{i}. 回合 {turn_id}: DIPs={dips}, 目标={objective}"
        )
    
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
    """降级响应：返回静默响应"""
    logger.warning(f"使用降级响应: {error_msg}")
    
    from agent.contracts.sc import CommandForSystem
    
    return {
        "strategy": {
            "response_type": "SILENT_RESPONSE",
            "command_for_de": None,
            "command_for_media_handler": None,
            "command_for_system": CommandForSystem(
                ms_update_this_turn=[],
                system_requests=[{
                    "type": "ERROR_LOG",
                    "message": f"SC 降级：{error_msg}"
                }],
                schedule_event=None
            ).model_dump()
        },
        "sc_emergent_plan": None
    }


def _log_sc_summary(output: SCOutput) -> None:
    dips = (
        ",".join(output.command_for_de.dip_chain_to_execute)
        if output.response_type == "COMMAND_DISPATCH" and output.command_for_de
        else "none"
    )
    objective = (
        output.command_for_de.holistic_turn_objective
        if output.response_type == "COMMAND_DISPATCH" and output.command_for_de
        else "none"
    )
    mmids = (
        ",".join(output.command_for_media_handler.mmid_package)
        if output.command_for_media_handler and output.command_for_media_handler.mmid_package
        else "none"
    )
    ms_updates = (
        ",".join(output.command_for_system.ms_update_this_turn)
        if output.command_for_system.ms_update_this_turn
        else "none"
    )
    logger.info(
        format_log(
            "SC_COMMAND",
            response=output.response_type,
            dips=dips,
            objective=objective,
            mmids=mmids,
            ms_updates=ms_updates,
            sys_requests=len(output.command_for_system.system_requests)
        )
    )
    if output.command_for_system.schedule_event:
        log_diag(
            logger,
            format_log(
                "SC_SCHEDULE",
                event=output.command_for_system.schedule_event.event_type,
                time=output.command_for_system.schedule_event.scheduled_time
            )
        )
