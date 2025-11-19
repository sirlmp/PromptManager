"""
状态管理模块

提供 SalesState 类型定义和状态初始化/更新函数
"""

from agent.state.types import (
    SalesState,
    messages_reducer,
    dip_execution_history_reducer,
    init_state
)

__all__ = [
    "SalesState",
    "messages_reducer",
    "dip_execution_history_reducer",
    "init_state"
]
