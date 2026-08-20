from abc import ABC, abstractmethod
from typing import Any, Dict, Optional
from pydantic import BaseModel


class RuleEvaluationResult(BaseModel):
    rule_id: str
    rule_name: str
    rule_type: str
    passed: bool
    mode: str # "enforce" or "shadow"
    severity: str = "MEDIUM"
    violation_reason: Optional[str] = None
    metadata: Dict[str, Any] = {}


class BaseRuleEvaluator(ABC):
    def __init__(self, rule_dict: Dict[str, Any]):
        self.rule_id = rule_dict.get("id", "unknown-rule")
        self.rule_name = rule_dict.get("name", "Unnamed Rule")
        self.rule_type = rule_dict.get("rule_type", "generic")
        self.tool_name = rule_dict.get("tool_name", "*")
        self.enabled = rule_dict.get("enabled", True)
        self.mode = rule_dict.get("mode", "enforce")
        self.severity = rule_dict.get("severity", "MEDIUM")
        self.config = rule_dict.get("config", {})

    def applies_to_tool(self, target_tool_name: str) -> bool:
        if not self.enabled:
            return False
        if self.tool_name == "*" or self.tool_name == target_tool_name:
            return True
        return False

    @abstractmethod
    async def evaluate(
        self,
        agent_id: str,
        session_id: str,
        tool_name: str,
        parameters: Dict[str, Any],
        context: Dict[str, Any],
    ) -> RuleEvaluationResult:
        pass
