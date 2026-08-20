import logging
from typing import Any, Dict, List, Optional
from src.rules.base import BaseRuleEvaluator, RuleEvaluationResult

logger = logging.getLogger("agent_waf.rules.scope")


class DataScopeRuleEvaluator(BaseRuleEvaluator):
    """
    Enforces tenant boundaries and data access scopes.
    Verifies that resource identifiers requested in parameters belong
    to the agent's authorized scope tokens specified in session context.
    """

    def __init__(self, rule_dict: Dict[str, Any]):
        super().__init__(rule_dict)
        self.scope_param_keys = self.config.get(
            "scope_param_keys", ["customer_id", "tenant_id", "org_id", "account_id"]
        )
        self.context_scope_key = self.config.get(
            "context_scope_key", "allowed_tenants"
        )
        self.strict_matching = self.config.get("strict_matching", True)

    def _extract_param_value(self, parameters: Dict[str, Any], key: str) -> Optional[Any]:
        if key in parameters:
            return parameters[key]
        # Search nested keys
        for k, v in parameters.items():
            if isinstance(v, dict):
                res = self._extract_param_value(v, key)
                if res is not None:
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
        # Retrieve agent's allowed scopes from context
        allowed_scopes = context.get(self.context_scope_key)
        
        # If context has no constraints, check if fallback key exists or permit if non-strict
        if allowed_scopes is None:
            # Check default context root
            if "scope" in context and isinstance(context["scope"], list):
                allowed_scopes = context["scope"]
            elif self.strict_matching:
                # If strict and no scope provided in context, allow or block based on rule configuration
                pass

        if allowed_scopes is not None:
            if isinstance(allowed_scopes, str):
                allowed_scopes = [allowed_scopes]
            allowed_scopes_set = set(str(s).strip().lower() for s in allowed_scopes)

            # Check every targeted scope parameter in request
            for scope_key in self.scope_param_keys:
                param_val = self._extract_param_value(parameters, scope_key)
                if param_val is not None:
                    target_val = str(param_val).strip().lower()
                    if target_val not in allowed_scopes_set:
                        violation_msg = (
                            f"Data Scope Violation: Parameter '{scope_key}' value '{param_val}' is outside "
                            f"the agent's authorized {self.context_scope_key} scope: {list(allowed_scopes)}"
                        )
                        logger.warning(f"[{self.mode.upper()}] {violation_msg}")
                        return RuleEvaluationResult(
                            rule_id=self.rule_id,
                            rule_name=self.rule_name,
                            rule_type=self.rule_type,
                            passed=False,
                            mode=self.mode,
                            severity=self.severity,
                            violation_reason=violation_msg,
                            metadata={
                                "attempted_scope": str(param_val),
                                "allowed_scopes": list(allowed_scopes),
                                "parameter_key": scope_key,
                            },
                        )

        return RuleEvaluationResult(
            rule_id=self.rule_id,
            rule_name=self.rule_name,
            rule_type=self.rule_type,
            passed=True,
            mode=self.mode,
            severity=self.severity,
        )
