from typing import Any, Dict, Optional
from pydantic import BaseModel, Field


class SecurityPolicyBase(BaseModel):
    name: str
    rule_type: str = Field(
        ...,
        description="One of: rate_limit, parameter_validation, data_scope, sequence"
    )
    tool_name: str = Field(default="*", description="Tool name or '*' for all tools")
    description: Optional[str] = None
    enabled: bool = True
    mode: str = Field(default="enforce", description="'enforce' or 'shadow'")
    severity: str = Field(default="MEDIUM", description="LOW, MEDIUM, HIGH, CRITICAL")
    config: Dict[str, Any] = Field(default_factory=dict)


class SecurityPolicyCreate(SecurityPolicyBase):
    id: str


class SecurityPolicyUpdate(BaseModel):
    name: Optional[str] = None
    enabled: Optional[bool] = None
    mode: Optional[str] = None
    severity: Optional[str] = None
    config: Optional[Dict[str, Any]] = None
    description: Optional[str] = None


class SecurityPolicyResponse(SecurityPolicyBase):
    id: str
    created_at: Optional[str] = None
    updated_at: Optional[str] = None
