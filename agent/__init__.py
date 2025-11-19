"""
Rika Sales Agent

多代理销售助手系统，基于 LangGraph 和 Pydantic AI。
"""

from agent.contracts.ae1 import AE1Output, PrimarySignal
from agent.contracts.ae2 import AE2Output, UserProfile, TransactionFacts
from agent.contracts.ae3 import AE3Output, SalesProcessSnapshot
from agent.contracts.sc import SCOutput, CommandForDE
from agent.contracts.de import DEOutput
from agent.contracts.base import (
    RikaMessage,
    ExternalObjectiveFact,
    PaymentStatus,
    LogisticsStatus,
)
from agent.state import (
    SalesState,
    init_state,
    messages_reducer,
    dip_execution_history_reducer,
)

__all__ = [
    # AE1
    "AE1Output",
    "PrimarySignal",
    # AE2
    "AE2Output",
    "UserProfile",
    "TransactionFacts",
    # AE3
    "AE3Output",
    "SalesProcessSnapshot",
    # SC
    "SCOutput",
    "CommandForDE",
    # DE
    "DEOutput",
    # Base
    "RikaMessage",
    "ExternalObjectiveFact",
    "PaymentStatus",
    "LogisticsStatus",
    # State
    "SalesState",
    "init_state",
    "messages_reducer",
    "dip_execution_history_reducer",
]
