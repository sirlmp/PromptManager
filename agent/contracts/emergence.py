"""
涌现机制输出契约

定义涌现信号和涌现 DIP 脚手架的数据结构。
"""

from pydantic import BaseModel, Field
from typing import Annotated, List, Dict, Any


class EmergentSignal(BaseModel):
    """涌现信号"""
    
    model_config = {"strict": True}
    
    id: Annotated[
        str,
        Field(description="信号 ID，格式: EMG_<Context>_<Action/State>")
    ]
    description: Annotated[
        str,
        Field(description="用一句话清晰地描述这个新行为及其关键上下文")
    ]
    examples: Annotated[List[str], Field(description="示例列表")]
    type: Annotated[str, Field(description="USER_INTENT 或 RISK")]
    priority: Annotated[str, Field(description="CRITICAL/HIGH/MEDIUM/LOW")]
    confidence: Annotated[
        float,
        Field(ge=0.0, le=1.0, description="置信度（0-1）")
    ]
    source_context: Annotated[
        str,
        Field(description="触发涌现的上下文摘要")
    ]


class EmergentDIPScaffold(BaseModel):
    """涌现 DIP 脚手架"""
    
    model_config = {"strict": True}
    
    dip_id: Annotated[
        str,
        Field(description="DIP ID，格式: EMG_<Context>_<Action>")
    ]
    is_emergent: Annotated[
        bool,
        Field(default=True, description="标记为涌现产物")
    ] = True
    holistic_objective: Annotated[
        str,
        Field(description="明确单一目的")
    ]
    core_concepts_to_convey: Annotated[
        List[str],
        Field(description="必须传达的骨干要点")
    ]
    key_phrases_to_include: Annotated[
        List[str],
        Field(description="高精度关键词")
    ]
    mandatory_elements: Annotated[
        Dict[str, Any],
        Field(description="强制结构（question/call_to_action 等）")
    ]
    tone_ids: Annotated[
        List[str],
        Field(description="从 Tone_Palette 选取的声调组合")
    ]
