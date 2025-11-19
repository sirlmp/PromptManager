"""涌现注册器模块"""

from agent.emergence.registry.catalog import (
    register_emergent_artifact,
    get_emergent_artifact,
)
from agent.emergence.registry.sinks import (
    persist_to_shadow,
    persist_to_assist_queue,
    persist_to_production,
)

__all__ = [
    "register_emergent_artifact",
    "get_emergent_artifact",
    "persist_to_shadow",
    "persist_to_assist_queue",
    "persist_to_production",
]
