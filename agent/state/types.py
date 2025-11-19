"""
状态管理类型定义

定义 SalesState 和相关的 Reducer 函数
"""

from typing import TypedDict, List, Dict, Any, Optional, Annotated
from datetime import datetime
from langgraph.graph import add_messages


# ========== Reducer 函数定义（必须在 TypedDict 之前） ==========

def messages_reducer(existing: List[Dict], new: List[Dict]) -> List[Dict]:
    """
    消息 Reducer：追加新消息到历史

    注意：LangGraph 的 add_messages 已经提供了基础的消息追加功能，
    这个函数主要用于需要自定义消息合并逻辑的场景。

    Args:
        existing: 现有消息列表
        new: 新消息列表

    Returns:
        合并后的消息列表
    """
    if existing is None:
        existing = []
    if new is None:
        new = []
    return existing + new


def dip_execution_history_reducer(
    existing: Optional[List[Dict]],
    new: Optional[List[Dict]]
) -> List[Dict]:
    """
    DIP 执行历史 Reducer：追加新执行记录

    保留最近 10 轮的执行历史（用于反重复检测）

    Args:
        existing: 现有执行历史
        new: 新执行记录

    Returns:
        合并后的执行历史（最多 10 条）
    """
    if existing is None:
        existing = []
    if new is None:
        new = []

    combined = existing + new
    # 只保留最近 10 轮
    return combined[-10:]


# ========== TypedDict 定义 ==========

class SalesState(TypedDict):
    """
    销售对话状态

    包含所有节点的输入输出字段，支持 LangGraph 的状态传递机制
    """

    # ===== 核心状态 =====
    role: str  # 角色 ID（role0/role1）
    messages: Annotated[List[Dict[str, Any]], add_messages]  # 对话历史（使用 LangGraph 的 add_messages Reducer）
    external_objective_facts: Optional[Dict[str, Any]]  # 外部客观事实（只读，防止对话串改）

    # ===== AE1 输出 =====
    intent: Optional[str]  # 主要意图 ID
    signals: Optional[Dict[str, Any]]  # 完整的 AE1Output
    ae1_emergent_signals: Optional[List[Dict[str, Any]]]  # 涌现信号列表

    # ===== AE2 输出 =====
    user_profile: Optional[Dict[str, Any]]  # 用户档案
    transaction_facts: Optional[Dict[str, Any]]  # 交易事实

    # ===== AE3 输出 =====
    journey_stage: Optional[str]  # 当前生命周期阶段
    phase_id: Optional[str]  # 当前子阶段
    archetype: Optional[str]  # 情境包 ID（废弃，使用 context_package_id）
    context_snapshot: Optional[Dict[str, Any]]  # 完整的 AE3Output
    ae3_emergent_context: Optional[Dict[str, Any]]  # 涌现情境
    context_package_id: Optional[str]  # 情境包 ID（顶层字段供 DE 消费）

    # ===== SC 输出 =====
    strategy: Optional[Dict[str, Any]]  # 完整的 SCOutput
    sc_emergent_plan: Optional[Dict[str, Any]]  # 涌现策略

    # ===== DE 输出 =====
    reply: Optional[str]  # 最终回复（拼接后的字符串）
    content_foreign: Optional[List[str]]  # 西班牙语消息列表（1-4 条）
    de_emergent_scaffold: Optional[Dict[str, Any]]  # 涌现 DIP 脚手架

    # ===== 元数据 =====
    current_timestamp: Optional[str]  # 当前时间戳（ISO 8601）
    is_fresh_user: Optional[bool]  # 是否为新用户（首次对话）

    # ===== 历史记录 =====
    dip_execution_history: Annotated[
        List[Dict[str, Any]],
        dip_execution_history_reducer
    ]  # DIP 执行历史（用于反重复检测，自动追加并保留最近10轮）


# ========== 初始化函数 ==========

def init_state(
    role: str,
    messages: List[Dict[str, Any]],
    is_fresh_user: bool = False,
    external_objective_facts: Optional[Dict[str, Any]] = None
) -> SalesState:
    """
    初始化销售对话状态

    Args:
        role: 角色 ID（role0/role1）
        messages: 初始消息列表（通常包含首条用户消息）
        is_fresh_user: 是否为新用户（首次对话）
        external_objective_facts: 外部客观事实（可选）

    Returns:
        初始化的 SalesState
    """
    return {
        # 核心状态
        "role": role,
        "messages": messages,
        "external_objective_facts": external_objective_facts,
        "current_timestamp": datetime.now().isoformat(),
        "is_fresh_user": is_fresh_user,

        # AE1 输出
        "intent": None,
        "signals": None,
        "ae1_emergent_signals": [],

        # AE2 输出
        "user_profile": None,
        "transaction_facts": None,

        # AE3 输出
        "journey_stage": None,
        "phase_id": None,
        "archetype": None,
        "context_snapshot": None,
        "ae3_emergent_context": None,
        "context_package_id": "CP_STANDARD",  # 默认情境包

        # SC 输出
        "strategy": None,
        "sc_emergent_plan": None,

        # DE 输出
        "reply": None,
        "content_foreign": [],
        "de_emergent_scaffold": None,

        # 历史记录
        "dip_execution_history": []
    }
