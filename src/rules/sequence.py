import logging
from typing import Any, Dict, List
from src.rules.base import BaseRuleEvaluator, RuleEvaluationResult
from src.database import get_redis_client

logger = logging.getLogger("agent_waf.rules.sequence")


class SequenceRuleEvaluator(BaseRuleEvaluator):
    """
    Enforces stateful session workflow dependencies.
    Requires that prerequisite tools were successfully executed in the current
    session before a sensitive or follow-up tool can be invoked.
    """

    def __init__(self, rule_dict: Dict[str, Any]):
        super().__init__(rule_dict)
        self.required_preceding_tools = self.config.get(
            "required_preceding_tools", []
        )
        self.allow_intervening_tools = self.config.get(
            "allow_intervening_tools", True
        )

    async def evaluate(
        self,
        agent_id: str,
        session_id: str,
        tool_name: str,
        parameters: Dict[str, Any],
        context: Dict[str, Any],
    ) -> RuleEvaluationResult:
        if not self.required_preceding_tools:
            return RuleEvaluationResult(
                rule_id=self.rule_id,
                rule_name=self.rule_name,
                rule_type=self.rule_type,
                passed=True,
                mode=self.mode,
                severity=self.severity,
            )

        session_key = f"waf:session:{session_id}:tool_history"

        try:
            redis = await get_redis_client()
            # Get full sequence of tools executed in this session
            executed_tools: List[str] = await redis.lrange(session_key, 0, -1)
            executed_set = set(executed_tools)

            # Check if all required prerequisite tools exist in history
            missing_prerequisites = [
                req for req in self.required_preceding_tools if req not in executed_set
            ]

            if missing_prerequisites:
                violation_msg = (
                    f"Sequence Violation: Tool '{tool_name}' cannot be called before prerequisite tool(s) "
                    f"{missing_prerequisites} have been successfully executed in session '{session_id}'."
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
                        "missing_prerequisites": missing_prerequisites,
                        "session_history": executed_tools,
                    },
                )

            return RuleEvaluationResult(
                rule_id=self.rule_id,
                rule_name=self.rule_name,
                rule_type=self.rule_type,
                passed=True,
                mode=self.mode,
                severity=self.severity,
                metadata={"session_history": executed_tools},
            )

        except Exception as e:
            logger.error(f"Error evaluating sequence rule {self.rule_id}: {e}", exc_info=True)
            return RuleEvaluationResult(
                rule_id=self.rule_id,
                rule_name=self.rule_name,
                rule_type=self.rule_type,
                passed=True,
                mode=self.mode,
                severity=self.severity,
                metadata={"error": str(e)},
            )

    @staticmethod
    async def record_tool_execution(session_id: str, tool_name: str):
        """
        Records that a tool was successfully executed in the session history.
        """
        try:
            redis = await get_redis_client()
            session_key = f"waf:session:{session_id}:tool_history"
            pipe = redis.pipeline()
            pipe.rpush(session_key, tool_name)
            pipe.expire(session_key, 86400) # Expire session state after 24h
            await pipe.execute()
        except Exception as e:
            logger.error(f"Failed to record tool execution in Redis: {e}")
