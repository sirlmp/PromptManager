"""
节点通用工具函数
"""

import logging
from typing import Dict, Any, List
from langchain_core.messages import BaseMessage

logger = logging.getLogger(__name__)


def convert_messages_to_dicts(messages: List) -> List[Dict[str, Any]]:
    """
    将 LangChain 消息对象转换为字典格式
    
    LangGraph 的 add_messages reducer 会将字典消息转换为 LangChain 的 BaseMessage 对象。
    此函数将它们转换回字典格式，以便在提示词渲染和 Agent 调用中使用。
    
    Args:
        messages: 消息列表（可能包含 BaseMessage 对象或字典）
    
    Returns:
        字典格式的消息列表
    """
    result = []
    for msg in messages:
        if isinstance(msg, BaseMessage):
            # LangChain 消息对象
            result.append({
                "role": msg.type,  # 'human', 'ai', 'system'
                "content": msg.content,
                **msg.additional_kwargs
            })
        elif isinstance(msg, dict):
            # 已经是字典
            result.append(msg)
        else:
            # 其他类型，尝试转换
            logger.warning(f"未知消息类型: {type(msg)}")
            result.append({"role": "unknown", "content": str(msg)})
    return result
