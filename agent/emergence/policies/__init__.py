"""涌现策略模块"""

from agent.emergence.policies.gates import should_enable_emergent_artifact
from agent.emergence.policies.conflicts import has_no_conflicts
from agent.emergence.policies.scoring import score_emergent_artifact

__all__ = [
    "should_enable_emergent_artifact",
    "has_no_conflicts",
    "score_emergent_artifact",
]
