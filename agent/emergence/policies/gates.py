"""
涌现门控策略（占位实现）

用途：判断涌现产物是否应该被启用
当前版本：返回 False（不启用涌现产物）
"""

from typing import Dict, Any


def should_enable_emergent_artifact(
    artifact: Dict[str, Any],
    state: Dict[str, Any]
) -> bool:
    """
    判断涌现产物是否应该被启用
    
    占位实现：始终返回 False
    
    Args:
        artifact: 涌现产物
        state: 当前状态
        
    Returns:
        False（占位，不启用涌现产物）
    """
    return False
