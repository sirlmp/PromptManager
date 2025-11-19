"""
SC 涌现检测器（占位实现）

用途：判断是否需要为 SC 节点触发涌现机制
当前版本：返回 False（不触发涌现）
"""

from typing import Dict, Any


def should_trigger_sc_emergence(state: Dict[str, Any]) -> bool:
    """
    判断是否需要触发 SC 涌现机制
    
    占位实现：始终返回 False
    
    Args:
        state: 当前状态
        
    Returns:
        False（占位，不触发涌现）
    """
    return False
