import time
import logging
from typing import Any, Dict
from src.rules.base import BaseRuleEvaluator, RuleEvaluationResult
from src.database import get_redis_client

logger = logging.getLogger("agent_waf.rules.rate_limit")


class RateLimitRuleEvaluator(BaseRuleEvaluator):
    """
    Sliding-window rate limiter utilizing Redis sorted sets.
    Accurately limits invocations within a dynamic rolling time window.
    """

    async def evaluate(
        self,
        agent_id: str,
        session_id: str,
        tool_name: str,
        parameters: Dict[str, Any],
        context: Dict[str, Any],
    ) -> RuleEvaluationResult:
        max_requests = self.config.get("max_requests", 5)
        window_seconds = self.config.get("window_seconds", 60)
        key_by = self.config.get("key_by", "session_id")

        if key_by == "agent_id":
            target_key_id = agent_id
        else:
            target_key_id = session_id

        redis_key = f"waf:ratelimit:{self.rule_id}:{target_key_id}:{tool_name}"
        now = time.time()
        window_start = now - window_seconds

        try:
            redis = await get_redis_client()
            
            # Atomic sliding window evaluation pipeline
            pipe = redis.pipeline()
            # Remove timestamps older than the sliding window
            pipe.zremrangebyscore(redis_key, 0, window_start)
            # Count current valid requests in the window
            pipe.zcard(redis_key)
            results = await pipe.execute()
            current_count = results[1]

            if current_count >= max_requests:
                violation_msg = (
                    f"Rate limit exceeded: {current_count + 1} calls attempted in "
                    f"{window_seconds}s window (limit: {max_requests} calls for tool '{tool_name}')"
                )
                logger.warning(f"[{self.mode.upper()}] {violation_msg} by {target_key_id}")
                return RuleEvaluationResult(
                    rule_id=self.rule_id,
                    rule_name=self.rule_name,
                    rule_type=self.rule_type,
                    passed=False,
                    mode=self.mode,
                    severity=self.severity,
                    violation_reason=violation_msg,
                    metadata={
                        "current_count": current_count + 1,
                        "max_requests": max_requests,
                        "window_seconds": window_seconds,
                    },
                )

            # Record this successful invocation timestamp
            add_pipe = redis.pipeline()
            add_pipe.zadd(redis_key, {f"{now}:{time.time_ns()}": now})
            add_pipe.expire(redis_key, window_seconds * 2)
            await add_pipe.execute()

            return RuleEvaluationResult(
                rule_id=self.rule_id,
                rule_name=self.rule_name,
                rule_type=self.rule_type,
                passed=True,
                mode=self.mode,
                severity=self.severity,
                metadata={
                    "current_count": current_count + 1,
                    "max_requests": max_requests,
                    "window_seconds": window_seconds,
                },
            )

        except Exception as e:
            logger.error(f"Error evaluating rate limit rule {self.rule_id}: {e}", exc_info=True)
            # Fail open or closed based on safety design (defaulting to safe pass with error log)
            return RuleEvaluationResult(
                rule_id=self.rule_id,
                rule_name=self.rule_name,
                rule_type=self.rule_type,
                passed=True,
                mode=self.mode,
                severity=self.severity,
                metadata={"error": str(e)},
            )
