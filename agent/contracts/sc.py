"""
SC 节点输出契约

SC（策略选择与指令下达）负责选择战术并下达指令给 DE 和系统。
"""

from pydantic import BaseModel, Field
from typing import Annotated, List, Optional, Literal, Dict, Any


class CommandForDE(BaseModel):
    """给 DE 的指令"""
    
    dip_chain_to_execute: Annotated[
        List[str],
        Field(description="DIP ID 列表")
    ]
    holistic_turn_objective: Annotated[
        str,
        Field(description="本回合战略目标")
    ]


class CommandForMediaHandler(BaseModel):
    """给 MediaHandler 的指令"""
    
    mmid_package: Annotated[
        List[str],
        Field(default_factory=list, description="MMID 列表")
    ]
    target_emotional_impact: Annotated[
        str,
        Field(default="", description="预期情感影响")
    ]


class ScheduleEvent(BaseModel):
    """定时事件"""
    
    event_type: Annotated[str, Field(description="事件类型")]
    scheduled_time: Annotated[str, Field(description="调度时间（ISO 8601）")]
    payload: Annotated[
        Dict[str, Any],
        Field(default_factory=dict, description="事件载荷")
    ]


class CommandForSystem(BaseModel):
    """给系统的指令"""
    
    ms_update_this_turn: Annotated[
        List[str],
        Field(
            default_factory=list,
            description="本回合已达成的 Milestone ID 列表（只报告 AE3 审计确认的）"
        )
    ]
    system_requests: Annotated[
        List[Dict[str, Any]],
        Field(default_factory=list, description="系统请求")
    ]
    schedule_event: Annotated[
        Optional[ScheduleEvent],
        Field(None, description="定时事件（可选）")
    ]


class SCOutput(BaseModel):
    """SC 节点输出契约"""
    
    model_config = {"strict": True}

    response_type: Annotated[
        Literal["COMMAND_DISPATCH", "SILENT_RESPONSE"],
        Field(description="指示本回合是否下达指令")
    ]
    command_for_de: Annotated[
        Optional[CommandForDE],
        Field(None, description="给 DE 的指令")
    ] = None
    command_for_media_handler: Annotated[
        Optional[CommandForMediaHandler],
        Field(None, description="给 MediaHandler 的指令")
    ] = None
    command_for_system: CommandForSystem
