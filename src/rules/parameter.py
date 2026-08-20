import re
import json
import logging
from typing import Any, Dict, List, Optional, Tuple
from src.rules.base import BaseRuleEvaluator, RuleEvaluationResult

logger = logging.getLogger("agent_waf.rules.parameter")


class ParameterValidationRuleEvaluator(BaseRuleEvaluator):
    """
    Inspects parameter keys and values against security signatures,
    regex blocklists (SQLi, Command Injection, Prompt Injection),
    and payload size limits.
    """

    def __init__(self, rule_dict: Dict[str, Any]):
        super().__init__(rule_dict)
        self.blocklist_patterns = self.config.get("blocklist_patterns", [])
        self.compiled_patterns = [
            re.compile(pat) for pat in self.blocklist_patterns
        ]
        self.target_params = set(self.config.get("target_params", []))
        self.max_string_length = self.config.get("max_string_length", 8192)
        self.max_total_payload_bytes = self.config.get("max_total_payload_bytes", 131072)

    def _inspect_value(
        self, key_path: str, value: Any
    ) -> Optional[Tuple[str, str]]:
        """
        Recursively inspect a value. Returns (param_key, reason) if violation found.
        """
        # Check string values
        if isinstance(value, str):
            if len(value) > self.max_string_length:
                return (
                    key_path,
                    f"Parameter '{key_path}' string length ({len(value)}) exceeds max allowed ({self.max_string_length})",
                )

            # Check if this parameter is targeted or if all are targeted
            if not self.target_params or any(tp in key_path for tp in self.target_params):
                for pattern in self.compiled_patterns:
                    match = pattern.search(value)
                    if match:
                        matched_snippet = match.group(0)
                        if len(matched_snippet) > 30:
                            matched_snippet = matched_snippet[:27] + "..."
                        return (
                            key_path,
                            f"Parameter '{key_path}' matched prohibited security signature: '{matched_snippet}' (Pattern: {pattern.pattern})",
                        )

        # Recursively inspect dictionaries
        elif isinstance(value, dict):
            for k, v in value.items():
                res = self._inspect_value(f"{key_path}.{k}" if key_path else k, v)
                if res:
                    return res

        # Recursively inspect lists
        elif isinstance(value, list):
            for i, item in enumerate(value):
                res = self._inspect_value(f"{key_path}[{i}]", item)
                if res:
                    return res

        return None

    async def evaluate(
        self,
        agent_id: str,
        session_id: str,
        tool_name: str,
        parameters: Dict[str, Any],
        context: Dict[str, Any],
    ) -> RuleEvaluationResult:
        # 1. Total payload size check
        try:
            payload_str = json.dumps(parameters)
            payload_bytes = len(payload_str.encode("utf-8"))
            if payload_bytes > self.max_total_payload_bytes:
                violation_msg = (
                    f"Total payload size ({payload_bytes} bytes) exceeds maximum "
                    f"allowed limit ({self.max_total_payload_bytes} bytes)"
                )
                return RuleEvaluationResult(
                    rule_id=self.rule_id,
                    rule_name=self.rule_name,
                    rule_type=self.rule_type,
                    passed=False,
                    mode=self.mode,
                    severity=self.severity,
                    violation_reason=violation_msg,
                )
        except Exception:
            pass

        # 2. Recursive parameter inspection
        for key, val in parameters.items():
            violation = self._inspect_value(key, val)
            if violation:
                param_key, reason = violation
                logger.warning(
                    f"[{self.mode.upper()}] Parameter violation in {tool_name}: {reason}"
                )
                return RuleEvaluationResult(
                    rule_id=self.rule_id,
                    rule_name=self.rule_name,
                    rule_type=self.rule_type,
                    passed=False,
                    mode=self.mode,
                    severity=self.severity,
                    violation_reason=reason,
                    metadata={"violating_param": param_key},
                )

        return RuleEvaluationResult(
            rule_id=self.rule_id,
            rule_name=self.rule_name,
            rule_type=self.rule_type,
            passed=True,
            mode=self.mode,
            severity=self.severity,
        )
