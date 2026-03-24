"""
Pydantic + dataclass schemas used across the agent layer.
"""
from dataclasses import dataclass, field


@dataclass
class PlanStep:
    step:       int
    tool:       str
    purpose:    str
    inputs:     dict  = field(default_factory=dict)
    depends_on: list  = field(default_factory=list)
    parallel:   bool  = False
    critical:   bool  = True
    timeout_ms: int   = 10000
    on_failure: str   = "abort"  # "abort" | "skip"


@dataclass
class Plan:
    steps:             list       # list[PlanStep]
    planner_directive: str = ""
