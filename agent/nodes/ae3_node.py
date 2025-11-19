"""
AE3 节点：流程审计与情境识别

基于 Legacy AE3 方法论实现：
- 步骤 1：上下文时间线重构与里程碑审计
- 步骤 2：流程定位（Process GPS）
- 步骤 3：情境包识别（Archetype Matching Algorithm）
"""

import logging
from datetime import datetime
from typing import Dict, Any

from agent.state.types import SalesState
from agent.contracts.ae3 import AE3Output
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


def ae3_node(state: SalesState) -> Dict[str, Any]:
    """
    AE3 节点：流程审计与情境识别
    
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
    logger.info(format_log("AE3_START"))
    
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
                node="ae3",
                role=role,
                variables=variables
            )
            logger.debug("提示词渲染完成")
        except Exception as e:
            logger.error(f"提示词渲染失败: {e}")
            # 降级策略：返回默认情境
            return _fallback_response(f"提示词渲染失败: {e}")
        
        # 步骤 3：调用 Pydantic AI Agent
        try:
            agent_and_model = create_agent_for_node(
                node_name="ae3",
                output_model=AE3Output,
                system_prompt=prompt["system"],
                retries=3
            )
            
            # 构建用户提示词
            user_prompt = f"""请审计以下对话的销售流程进度并识别用户情境：

最新消息：{latest_message}

完整对话历史：
{_format_conversation_history(messages_dict)}

当前时间：{variables['current_timestamp']}
"""
            
            output: AE3Output = run_structured_agent(agent_and_model, user_prompt)
            _log_snapshot_summary(output)
            
        except Exception as e:
            logger.error(f"AE3 Agent 调用失败: {e}")
            # 降级策略：返回默认情境
            return _fallback_response(f"Agent 调用失败: {e}")
        
        # 步骤 4：更新状态
        snapshot = output.ae3_sales_process_snapshot
        
        return {
            "journey_stage": snapshot.process_gps.stage_id,
            "phase_id": snapshot.process_gps.phase_id,
            "archetype": output.context_package_id,  # 保留向后兼容
            "context_snapshot": snapshot.model_dump(),
            "ae3_emergent_context": None,  # 涌现情境（暂未实现）
            "context_package_id": output.context_package_id
        }
    
    except Exception as e:
        logger.error(f"AE3 节点执行失败: {e}", exc_info=True)
        return _fallback_response(f"节点执行失败: {e}")


def _format_conversation_history(messages: list) -> str:
    """格式化对话历史"""
    if not messages:
        return "（无对话历史）"
    
    formatted = []
    for i, msg in enumerate(messages, 1):
        role = msg.get("role", "unknown")
        content = msg.get("content", "")
        timestamp = msg.get("user_local_timestamp", "")
        formatted.append(f"{i}. [{role}] {content} (时间: {timestamp})")
    
    return "\n".join(formatted)


def _fallback_response(error_msg: str) -> Dict[str, Any]:
    """降级响应：返回默认情境"""
    logger.warning(f"使用降级响应: {error_msg}")
    
    from agent.contracts.ae3 import (
        SalesProcessSnapshot, ProcessGPS, MilestoneContext,
        StateAssessment, KeyMetrics, TacticalOpportunities, ContextInsight
    )
    
    # 创建默认快照
    default_snapshot = SalesProcessSnapshot(
        process_gps=ProcessGPS(
            stage_id="DIAG",
            phase_id="INITIAL_CONTACT",
            milestone_context=MilestoneContext(
                last_achieved_milestone_id="MS_CONVERSATION_START",
                time_since_last_milestone_hours=0
            )
        ),
        state_assessment=StateAssessment(
            current_state_summary="系统降级：使用默认情境",
            state_tags=["FALLBACK"],
            key_metrics=KeyMetrics(
                time_in_current_phase_hours=0,
                user_response_latency_trend="STABLE"
            )
        ),
        tactical_opportunities=TacticalOpportunities(
            recommended_campaigns=[],
            next_logical_milestone="MS_PROBLEM_ACKNOWLEDGED",
            decision_support_notes_for_sc=f"降级原因：{error_msg}"
        ),
        context_insight=ContextInsight(
            context_package_id="CP_STANDARD",
            user_emotional_state="NEUTRAL",
            trust_indicator="UNKNOWN",
            urgency_indicator="NONE",
            confidence_score=0.0
        )
    )
    
    return {
        "journey_stage": "DIAG",
        "phase_id": "INITIAL_CONTACT",
        "archetype": "CP_STANDARD",
        "context_snapshot": default_snapshot.model_dump(),
        "ae3_emergent_context": None,
        "context_package_id": "CP_STANDARD"
    }


def _log_snapshot_summary(output: AE3Output) -> None:
    snapshot = output.ae3_sales_process_snapshot
    gps = snapshot.process_gps
    ctx = snapshot.context_insight
    tactical = snapshot.tactical_opportunities
    logger.info(
        format_log(
            "AE3_SNAPSHOT",
            stage=gps.stage_id,
            phase=gps.phase_id,
            milestone=gps.milestone_context.last_achieved_milestone_id,
            context=output.context_package_id,
            emotion=ctx.user_emotional_state,
            trust=ctx.trust_indicator,
            urgency=ctx.urgency_indicator,
            next=tactical.next_logical_milestone
        )
    )
    log_diag(
        logger,
        f"AE3_STATE_SUMMARY | {snapshot.state_assessment.current_state_summary}"
    )
