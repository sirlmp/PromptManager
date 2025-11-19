"""
基础数据模型

定义系统核心的数据结构，包括消息模型和外部客观事实。
"""

from pydantic import BaseModel, Field
from typing import Annotated, Union, Dict, Optional, Literal
from enum import Enum
from datetime import datetime


class RikaMessage(BaseModel):
    """Rika 系统的标准消息格式"""
    
    source: Annotated[
        str,
        Field(description="消息来源: 'user' | 'system' | 'assistant'")
    ]
    content: Annotated[
        Union[str, Dict],
        Field(description="消息内容（字符串或对象）")
    ]
    user_local_timestamp: Annotated[
        str,
        Field(description="用户当地时间（ISO 8601 格式）")
    ]


class SystemTimestamp(BaseModel):
    """系统当前时间"""
    
    utc_iso: Annotated[
        str,
        Field(description="系统当前的UTC时间 (ISO 8601格式)")
    ]


class PaymentMethodEnum(str, Enum):
    """支付方式代码"""
    COD = "COD"  # 货到付款


class PaymentStatus(BaseModel):
    """支付状态"""
    
    payment_method: Annotated[
        PaymentMethodEnum,
        Field(description="支付方式")
    ]
    state: Annotated[
        Literal['PENDING', 'RECEIVED', 'FAILED', 'REFUNDED'],
        Field(description="支付的当前状态")
    ]
    payment_amount: Annotated[
        Optional[float],
        Field(description="支付金额")
    ] = None
    payment_timestamp: Annotated[
        Optional[str],
        Field(description="该状态最后更新的UTC时间戳 (ISO 8601格式)")
    ] = None


class ShippingStatusEnum(str, Enum):
    """物流状态代码"""
    NOT_SHIPPED = "NOT_SHIPPED"  # 未发货
    SHIPPED = "SHIPPED"  # 已发货
    DELIVERY = "DELIVERY"  # 派送中
    DELIVERED = "DELIVERED"  # 已签收
    EXCEPTION = "EXCEPTION"  # 异常状态


class LogisticsStatus(BaseModel):
    """物流状态"""
    
    shipping_status: Annotated[
        ShippingStatusEnum,
        Field(description="包裹的当前物流状态")
    ]
    tracking_number: Annotated[
        Optional[str],
        Field(description="物流单号")
    ] = None
    delivery_confirmed: Annotated[
        Optional[bool],
        Field(description="物流收货确认状态")
    ] = None
    delivery_timestamp: Annotated[
        Optional[str],
        Field(description="该状态最后更新的UTC时间戳 (ISO 8601格式)")
    ] = None


class ExternalObjectiveFact(BaseModel):
    """
    外部客观事实（不可辩驳）

    由外部系统提供，连接虚拟对话与物理世界的桥梁。
    这些事实不能被用户的对话内容修改，只能由外部系统更新。
    
    安全性设计：
    - 防串改：即使用户在对话中声称"我已经付款了"，系统仍以 payment_status.state 为准
    - 单一真相来源：支付和物流状态只能由外部系统（支付网关、物流 API）更新
    - 审计追溯：每个状态变更都有时间戳，可追溯历史
    - 节点只读：所有节点可以读取 external_objective_facts，但不能修改
    """
    
    system_timestamp: Annotated[
        SystemTimestamp,
        Field(description="系统当前时间")
    ]
    payment_status: Annotated[
        PaymentStatus,
        Field(description="外部支付网关同步的支付状态")
    ]
    logistics_status: Annotated[
        LogisticsStatus,
        Field(description="物流状态")
    ]
