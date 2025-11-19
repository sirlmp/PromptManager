"""
AE3 节点输出契约

AE3（流程审计与情境识别）负责审计销售流程进度并识别用户情境。
"""

from pydantic import BaseModel, Field
from typing import Annotated, List, Literal


class MilestoneContext(BaseModel):
    """里程碑上下文"""
    
    last_achieved_milestone_id: Annotated[
        str,
        Field(description="最后达成的里程碑 ID")
    ]
    time_since_last_milestone_hours: Annotated[
        int,
        Field(description="距离最后里程碑的时间（小时）")
    ]


class ProcessGPS(BaseModel):
    """流程定位"""
    
    stage_id: Annotated[str, Field(description="当前生命周期阶段")]
    phase_id: Annotated[str, Field(description="当前子阶段")]
    milestone_context: MilestoneContext


class KeyMetrics(BaseModel):
    """关键指标"""
    
    time_in_current_phase_hours: Annotated[
        int,
        Field(description="在当前 phase 停留的时间（小时）")
    ]
    user_response_latency_trend: Annotated[
        Literal["IMPROVING", "STABLE", "WORSENING"],
        Field(description="用户响应延迟趋势")
    ]


class StateAssessment(BaseModel):
    """状态评估"""
    
    current_state_summary: Annotated[
        str,
        Field(description="高度凝练的自然语言摘要")
    ]
    state_tags: Annotated[List[str], Field(description="状态标签数组")]
    key_metrics: KeyMetrics


class TacticalOpportunities(BaseModel):
    """战术机遇"""
    
    recommended_campaigns: Annotated[
        List[str],
        Field(description="推荐的战役 ID 列表")
    ]
    next_logical_milestone: Annotated[
        str,
        Field(description="下一个逻辑里程碑")
    ]
    decision_support_notes_for_sc: Annotated[
        str,
        Field(description="为 SC 提供的决策支持注释")
    ]


class ContextInsight(BaseModel):
    """情境洞察"""
    
    context_package_id: Annotated[str, Field(description="情境包 ID")]
    user_emotional_state: Annotated[str, Field(description="用户情绪状态")]
    trust_indicator: Annotated[
        Literal["LOW", "MEDIUM", "HIGH", "UNKNOWN"],
        Field(description="信任度指标")
    ]
    urgency_indicator: Annotated[
        Literal["NONE", "LOW", "MEDIUM", "HIGH", "CRITICAL"],
        Field(description="紧迫度指标")
    ]
    confidence_score: Annotated[
        float,
        Field(ge=0.0, le=1.0, description="情境判断置信度（0-1）")
    ]


class SalesProcessSnapshot(BaseModel):
    """销售流程快照"""
    
    process_gps: ProcessGPS
    state_assessment: StateAssessment
    tactical_opportunities: TacticalOpportunities
    context_insight: Annotated[
        ContextInsight,
        Field(description="情境洞察（必填：包含情境包、情绪、信任度、紧迫度）")
    ]


class AE3Output(BaseModel):
    """AE3 节点输出契约"""
    
    model_config = {"strict": True}

    ae3_sales_process_snapshot: Annotated[
        SalesProcessSnapshot,
        Field(description="完整的销售流程快照")
    ]
    context_package_id: Annotated[
        str,
        Field(description="情境包 ID（顶层字段，供 DE 直接消费）")
    ]
