import time
import yaml
import logging
from typing import Any, Dict, List, Optional, Tuple
from config.settings import settings
from src.rules.base import BaseRuleEvaluator, RuleEvaluationResult
from src.rules.rate_limit import RateLimitRuleEvaluator
from src.rules.parameter import ParameterValidationRuleEvaluator
from src.rules.scope import DataScopeRuleEvaluator
from src.rules.sequence import SequenceRuleEvaluator
from src.schemas.proxy import Disposition, RuleEvaluationDetail

logger = logging.getLogger("agent_waf.engine")


class WAFEngine:
    """
    Master Agent WAF Engine.
    Orchestrates policy loading, evaluation pipeline, shadow mode handling,
    parameter sanitization, and disposition calculation.
    """

    def __init__(self):
        self.rules: List[BaseRuleEvaluator] = []
        self.global_mode = settings.WAF_GLOBAL_MODE
        self.load_rules_from_yaml()

    def _instantiate_evaluator(self, rule_dict: Dict[str, Any]) -> Optional[BaseRuleEvaluator]:
        rtype = rule_dict.get("rule_type")
        if rtype == "rate_limit":
            return RateLimitRuleEvaluator(rule_dict)
        elif rtype == "parameter_validation":
            return ParameterValidationRuleEvaluator(rule_dict)
        elif rtype == "data_scope":
            return DataScopeRuleEvaluator(rule_dict)
        elif rtype == "sequence":
            return SequenceRuleEvaluator(rule_dict)
        else:
            logger.warning(f"Unknown rule type: {rtype}")
            return None

    def load_rules_from_yaml(self, config_path: Optional[str] = None):
        path = config_path or settings.RULES_CONFIG_PATH
        try:
            with open(path, "r", encoding="utf-8") as f:
                data = yaml.safe_load(f) or {}

            self.global_mode = data.get("global_mode", settings.WAF_GLOBAL_MODE)
            raw_rules = data.get("rules", [])
            loaded_evaluators = []

            for r in raw_rules:
                evaluator = self._instantiate_evaluator(r)
                if evaluator:
                    loaded_evaluators.append(evaluator)

            self.rules = loaded_evaluators
            logger.info(
                f"WAF Engine initialized with {len(self.rules)} rules. Global mode: {self.global_mode}"
            )
        except Exception as e:
            logger.error(f"Failed to load rules from YAML: {e}", exc_info=True)

    def load_rules_from_db_list(self, db_policies: List[Dict[str, Any]], global_mode: Optional[str] = None):
        if global_mode:
            self.global_mode = global_mode
        loaded = []
        for p in db_policies:
            ev = self._instantiate_evaluator(p)
            if ev:
                loaded.append(ev)
        self.rules = loaded
        logger.info(f"WAF Engine reloaded {len(self.rules)} rules from database.")

    def sanitize_parameters(self, params: Dict[str, Any]) -> Dict[str, Any]:
        """
        Sanitizes sensitive values (passwords, tokens, CVVs, API keys) for safe logging.
        """
        sensitive_keys = {
            "password", "secret", "token", "api_key", "cvv", "card_number",
            "auth", "authorization", "private_key"
        }
        sanitized = {}
        for k, v in params.items():
            k_lower = k.lower()
            if any(s in k_lower for s in sensitive_keys):
                sanitized[k] = "********"
            elif isinstance(v, dict):
                sanitized[k] = self.sanitize_parameters(v)
            elif isinstance(v, list):
                sanitized[k] = [
                    self.sanitize_parameters(item) if isinstance(item, dict) else item
                    for item in v
                ]
            else:
                sanitized[k] = v
        return sanitized

    async def evaluate_tool_call(
        self,
        agent_id: str,
        session_id: str,
        tool_name: str,
        parameters: Dict[str, Any],
        context: Dict[str, Any],
    ) -> Tuple[Disposition, List[RuleEvaluationDetail], Optional[str], Optional[str], Optional[str], Optional[str], float]:
        """
        Evaluates all applicable rules for this invocation.
        Returns:
            (disposition, evaluation_details, blocking_rule_id, blocking_rule_name, violation_reason, severity, waf_latency_ms)
        """
        start_time = time.perf_counter()

        applicable_rules = [
            rule for rule in self.rules if rule.applies_to_tool(tool_name)
        ]

        evaluation_details: List[RuleEvaluationDetail] = []
        blocking_rule_id: Optional[str] = None
        blocking_rule_name: Optional[str] = None
        violation_reason: Optional[str] = None
        severity: Optional[str] = None

        has_enforce_violation = False
        has_shadow_violation = False

        for rule in applicable_rules:
            res: RuleEvaluationResult = await rule.evaluate(
                agent_id=agent_id,
                session_id=session_id,
                tool_name=tool_name,
                parameters=parameters,
                context=context,
            )

            detail = RuleEvaluationDetail(
                rule_id=res.rule_id,
                rule_name=res.rule_name,
                rule_type=res.rule_type,
                passed=res.passed,
                mode=res.mode,
                violation_reason=res.violation_reason,
                severity=res.severity,
            )
            evaluation_details.append(detail)

            if not res.passed:
                # Check effective mode (rule mode vs global override)
                effective_mode = self.global_mode if self.global_mode != "enforce" else res.mode

                if effective_mode == "enforce":
                    has_enforce_violation = True
                    if blocking_rule_id is None: # Capture primary blocking rule
                        blocking_rule_id = res.rule_id
                        blocking_rule_name = res.rule_name
                        violation_reason = res.violation_reason
                        severity = res.severity
                    # Stop further processing on hard enforce block
                    break
                elif effective_mode == "shadow":
                    has_shadow_violation = True
                    if blocking_rule_id is None:
                        blocking_rule_id = res.rule_id
                        blocking_rule_name = res.rule_name
                        violation_reason = f"[SHADOW MODE] {res.violation_reason}"
                        severity = res.severity

        waf_latency_ms = round((time.perf_counter() - start_time) * 1000, 3)

        # Compute disposition
        if self.global_mode == "disabled":
            disposition = Disposition.ALLOW
        elif has_enforce_violation:
            disposition = Disposition.BLOCK
        elif has_shadow_violation:
            disposition = Disposition.SHADOW_BLOCK
        else:
            disposition = Disposition.ALLOW

        return (
            disposition,
            evaluation_details,
            blocking_rule_id,
            blocking_rule_name,
            violation_reason,
            severity,
            waf_latency_ms,
        )


# Global Singleton Instance
waf_engine = WAFEngine()
