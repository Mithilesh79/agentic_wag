from enum import Enum
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field


class Disposition(str, Enum):
    ALLOW = "ALLOW"
    BLOCK = "BLOCK"
    SHADOW_BLOCK = "SHADOW_BLOCK"


class RuleEvaluationDetail(BaseModel):
    rule_id: str
    rule_name: str
    rule_type: str
    passed: bool
    mode: str # "enforce" or "shadow"
    violation_reason: Optional[str] = None
    severity: str = "MEDIUM"


class ToolInvocationRequest(BaseModel):
    agent_id: str = Field(..., description="Unique identifier for the agent invoking the tool")
    session_id: str = Field(..., description="Current session/conversation ID")
    tool_name: str = Field(..., description="Target tool name to execute")
    parameters: Dict[str, Any] = Field(default_factory=dict, description="Arguments passed to the tool")
    context: Dict[str, Any] = Field(
        default_factory=dict,
        description="Execution context (e.g. allowed_tenants, allowed_departments, auth_token)"
    )


class ToolInvocationResponse(BaseModel):
    success: bool
    disposition: Disposition
    tool_name: str
    data: Optional[Any] = None
    error: Optional[str] = None
    audit_id: str
    blocking_rule_id: Optional[str] = None
    blocking_rule_name: Optional[str] = None
    violation_reason: Optional[str] = None
    rule_evaluations: List[RuleEvaluationDetail] = Field(default_factory=list)
    waf_latency_ms: float = 0.0
    backend_latency_ms: Optional[float] = 0.0
