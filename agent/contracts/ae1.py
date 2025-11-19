"""
AE1 节点输出契约

AE1（意图识别与信号检测分析师）负责从用户消息中识别核心意图和行为信号。
"""

from pydantic import BaseModel, Field
from typing import Annotated, Literal


class PrimarySignal(BaseModel):
    """主要信号对象"""
    
    type: Annotated[
        Literal["USER_INTENT", "RISK", "SYSTEM_EVENT"],
        Field(description="信号的基本分类")
    ]
    id: Annotated[
        str,
        Field(description="信号的唯一标识符，来自 Action 库，格式: ACT_<PHASE>_<KIND>_<SIGNAL>")
    ]
    priority: Annotated[
        Literal["CRITICAL", "HIGH", "MEDIUM", "LOW"],
        Field(description="战术优先级")
    ]
    description: Annotated[
        str,
        Field(description="简明扼要的自然语言描述，为 SC 提供即时上下文")
    ]
    is_emergent: Annotated[
        bool,
        Field(default=False, description="是否为涌现创造的信号")
    ] = False


class AE1Output(BaseModel):
    """AE1 节点输出契约"""
    
    primary_signal: Annotated[
        PrimarySignal,
        Field(description="本回合最关键的主要信号")
    ]
    is_repetitive_signal: Annotated[
        bool,
        Field(
            default=False,
            description='当且仅当当前回合的"问答对"在问题和回答两个维度上都与上一回合构成重复时，才为 true'
        )
    ] = False
    basis_for_judgment: Annotated[
        str,
        Field(description="做出判断所依据的核心对话片段或逻辑摘要")
    ]
