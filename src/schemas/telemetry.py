from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field


class TelemetryEvent(BaseModel):
    event_type: str = "AUDIT_EVENT" # AUDIT_EVENT, METRICS_UPDATE, POLICY_CHANGE
    audit_id: str
    timestamp: str
    agent_id: str
    session_id: str
    tool_name: str
    disposition: str # ALLOW, BLOCK, SHADOW_BLOCK
    passed: bool
    blocking_rule: Optional[str] = None
    violation_reason: Optional[str] = None
    severity: Optional[str] = None
    waf_latency_ms: float
    parameters_summary: str


class MetricStats(BaseModel):
    total_invocations: int = 0
    allowed_count: int = 0
    blocked_count: int = 0
    shadow_count: int = 0
    block_rate_percentage: float = 0.0
    avg_waf_latency_ms: float = 0.0
    top_threat_rules: List[Dict[str, Any]] = Field(default_factory=list)
    recent_events_count_per_minute: List[int] = Field(default_factory=list)


class AttackSimulationRequest(BaseModel):
    attack_type: str = Field(
        ...,
        description="One of: 'rate_limit', 'sql_injection', 'command_injection', 'scope_escape', 'sequence_violation', 'shadow_mode'"
    )
    agent_id: Optional[str] = "demo-agent-01"
    session_id: Optional[str] = None
