"""
AE2 节点输出契约

AE2（事实提取与用户档案构建）负责从对话中提取事实并构建用户档案。
"""

from pydantic import BaseModel, Field
from typing import Annotated, List


class PersonalMetrics(BaseModel):
    """个人指标"""
    
    age: Annotated[int, Field(default=0, description="年龄（岁）")] = 0
    duration_minutes: Annotated[int, Field(default=0, description="持续时长（分钟）")] = 0
    size_cm: Annotated[int, Field(default=0, description="当前尺寸（厘米）")] = 0
    hardness_level: Annotated[int, Field(default=0, description="硬度等级（1-4）", ge=0, le=4)] = 0
    ideal_size_cm: Annotated[int, Field(default=0, description="理想尺寸（厘米）")] = 0
    erectile_dysfunction_duration_months: Annotated[
        int,
        Field(default=0, description="勃起障碍持续时长（月）")
    ] = 0
    has_morning_erection: Annotated[
        str,
        Field(default="NOT_CAPTURED", description="是否有晨勃")
    ] = "NOT_CAPTURED"
    past_medication_used: Annotated[
        str,
        Field(default="NOT_CAPTURED", description="过往用药")
    ] = "NOT_CAPTURED"
    chronic_diseases: Annotated[
        str,
        Field(default="NOT_CAPTURED", description="慢性病")
    ] = "NOT_CAPTURED"
    masturbation_frequency: Annotated[
        str,
        Field(default="NOT_CAPTURED", description="手淫频率")
    ] = "NOT_CAPTURED"


class InteractionHistory(BaseModel):
    """交互历史"""
    
    objections_raised: Annotated[
        List[str],
        Field(default_factory=list, description="提出的异议列表")
    ]
    questions_asked: Annotated[
        List[str],
        Field(default_factory=list, description="提出的问题列表")
    ]


class UserProfile(BaseModel):
    """用户档案"""
    
    personal_metrics: PersonalMetrics
    reported_problems: Annotated[
        List[str],
        Field(
            default_factory=list,
            description="报告的问题列表: EARLY_EJACULATION | INSUFFICIENT_HARDNESS | ERECTILE_DYSFUNCTION | SMALL_PENIS"
        )
    ]
    interaction_history: InteractionHistory


class ShippingAddress(BaseModel):
    """收货地址"""
    
    full_address: Annotated[
        str,
        Field(default="NOT_CAPTURED", description="完整地址")
    ] = "NOT_CAPTURED"
    recipient_name: Annotated[
        str,
        Field(default="NOT_CAPTURED", description="收件人姓名")
    ] = "NOT_CAPTURED"
    phone_number: Annotated[
        str,
        Field(default="NOT_CAPTURED", description="电话号码")
    ] = "NOT_CAPTURED"


class TransactionFacts(BaseModel):
    """交易事实"""
    
    selected_plan: Annotated[
        str,
        Field(default="NOT_CAPTURED", description="选择的方案（A | B）")
    ] = "NOT_CAPTURED"
    confirmed_price: Annotated[int, Field(default=0, description="确认的价格")] = 0
    shipping_address: ShippingAddress


class AE2Output(BaseModel):
    """AE2 节点输出契约"""
    
    model_config = {"strict": True}

    user_profile: UserProfile
    transaction_facts: TransactionFacts
