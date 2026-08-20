import logging
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from src.database import get_db_session
from src.schemas.proxy import (
    Disposition,
    ToolInvocationRequest,
    ToolInvocationResponse,
)
from src.rules.engine import waf_engine
from src.rules.sequence import SequenceRuleEvaluator
from src.services.proxy_service import proxy_service
from src.services.audit_service import audit_service

logger = logging.getLogger("agent_waf.api.proxy")

router = APIRouter(prefix="/v1/waf", tags=["WAF Tool Proxy"])


@router.post("/invoke", response_model=ToolInvocationResponse)
async def invoke_tool_through_waf(
    request: ToolInvocationRequest,
    db: AsyncSession = Depends(get_db_session),
):
    """
    Transparent WAF Proxy Ingress:
    Intercepts, evaluates, and logs all agent tool invocations before forwarding.
    """
    # 1. Sanitize parameters for safe audit storage
    sanitized_params = waf_engine.sanitize_parameters(request.parameters)

    # 2. Multi-rule security pipeline evaluation
    (
        disposition,
        eval_details,
        blocking_rule_id,
        blocking_rule_name,
        violation_reason,
        severity,
        waf_latency_ms,
    ) = await waf_engine.evaluate_tool_call(
        agent_id=request.agent_id,
        session_id=request.session_id,
        tool_name=request.tool_name,
        parameters=request.parameters,
        context=request.context,
    )

    # 3. Handle BLOCK Disposition (Hard Reject)
    if disposition == Disposition.BLOCK:
        http_status_code = status.HTTP_403_FORBIDDEN
        if blocking_rule_id and "rate-limit" in blocking_rule_id:
            http_status_code = status.HTTP_429_TOO_MANY_REQUESTS

        audit_entry = await audit_service.record_audit_log(
            db=db,
            agent_id=request.agent_id,
            session_id=request.session_id,
            tool_name=request.tool_name,
            parameters=request.parameters,
            sanitized_parameters=sanitized_params,
            context=request.context,
            disposition=Disposition.BLOCK,
            passed=False,
            blocking_rule_id=blocking_rule_id,
            blocking_rule_name=blocking_rule_name,
            violation_reason=violation_reason,
            severity=severity,
            rule_evaluations=eval_details,
            waf_latency_ms=waf_latency_ms,
            backend_latency_ms=0.0,
            http_status=http_status_code,
        )

        return ToolInvocationResponse(
            success=False,
            disposition=Disposition.BLOCK,
            tool_name=request.tool_name,
            data=None,
            error=f"WAF Policy Block: {violation_reason}",
            audit_id=audit_entry.id,
            blocking_rule_id=blocking_rule_id,
            blocking_rule_name=blocking_rule_name,
            violation_reason=violation_reason,
            rule_evaluations=eval_details,
            waf_latency_ms=waf_latency_ms,
            backend_latency_ms=0.0,
        )

    # 4. Handle ALLOW or SHADOW_BLOCK Disposition (Forward Execution)
    (
        success,
        response_data,
        err_msg,
        backend_latency_ms,
        backend_http_status,
    ) = await proxy_service.forward_tool_invocation(
        tool_name=request.tool_name,
        parameters=request.parameters,
    )

    # If allowed, record successful tool invocation into session state
    if success and disposition == Disposition.ALLOW:
        await SequenceRuleEvaluator.record_tool_execution(
            session_id=request.session_id, tool_name=request.tool_name
        )

    # Record immutable audit log
    audit_entry = await audit_service.record_audit_log(
        db=db,
        agent_id=request.agent_id,
        session_id=request.session_id,
        tool_name=request.tool_name,
        parameters=request.parameters,
        sanitized_parameters=sanitized_params,
        context=request.context,
        disposition=disposition,
        passed=(disposition == Disposition.ALLOW),
        blocking_rule_id=blocking_rule_id,
        blocking_rule_name=blocking_rule_name,
        violation_reason=violation_reason,
        severity=severity,
        rule_evaluations=eval_details,
        waf_latency_ms=waf_latency_ms,
        backend_latency_ms=backend_latency_ms,
        http_status=backend_http_status,
    )

    return ToolInvocationResponse(
        success=success,
        disposition=disposition,
        tool_name=request.tool_name,
        data=response_data,
        error=err_msg,
        audit_id=audit_entry.id,
        blocking_rule_id=blocking_rule_id,
        blocking_rule_name=blocking_rule_name,
        violation_reason=violation_reason,
        rule_evaluations=eval_details,
        waf_latency_ms=waf_latency_ms,
        backend_latency_ms=backend_latency_ms,
    )
