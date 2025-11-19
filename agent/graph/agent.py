"""
LangGraph 主图：销售对话编排

流程：[AE1, AE2, AE3] 并行 → SC → DE
"""

import logging
from typing import Any, Dict

from langgraph.graph import StateGraph, START, END

from agent.state.types import SalesState
from agent.nodes.ae1_node import ae1_node
from agent.nodes.ae2_node import ae2_node
from agent.nodes.ae3_node import ae3_node
from agent.nodes.sc_node import sc_node
from agent.nodes.de_node import de_node

logger = logging.getLogger(__name__)


def create_sales_graph() -> StateGraph:
    """
    创建销售对话主图
    
    拓扑结构：
    - START → [ae1, ae2, ae3] (并行执行)
    - [ae1, ae2, ae3] → sc (汇聚)
    - sc → de (串行)
    - de → END
    
    Returns:
        编译后的 StateGraph
    """
    # 创建图，使用 SalesState 作为状态 schema
    graph = StateGraph(SalesState)
    
    # 添加节点
    graph.add_node("ae1", ae1_node)
    graph.add_node("ae2", ae2_node)
    graph.add_node("ae3", ae3_node)
    graph.add_node("sc", sc_node)
    graph.add_node("de", de_node)
    
    # 定义并行边：START → [ae1, ae2, ae3]
    graph.add_edge(START, "ae1")
    graph.add_edge(START, "ae2")
    graph.add_edge(START, "ae3")
    
    # 定义汇聚边：[ae1, ae2, ae3] → sc
    graph.add_edge("ae1", "sc")
    graph.add_edge("ae2", "sc")
    graph.add_edge("ae3", "sc")
    
    # 定义串行边：sc → de → END
    graph.add_edge("sc", "de")
    graph.add_edge("de", END)
    
    logger.info("销售对话主图创建完成")
    return graph


# 编译图并导出（供 langgraph.json 引用）
agent = create_sales_graph().compile()

logger.info("销售对话主图编译完成，可通过 'agent.graph.agent:agent' 引用")
