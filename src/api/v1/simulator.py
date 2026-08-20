import uuid
import logging
from typing import Any, Dict, List
from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from src.database import get_db_session
from src.schemas.proxy import ToolInvocationRequest
from src.schemas.telemetry import AttackSimulationRequest
from src.api.v1.proxy import invoke_tool_through_waf

logger = logging.getLogger("agent_waf.api.simulator")

router = APIRouter(prefix="/v1/simulate", tags=["Attack Simulator"])


@router.post("/attack")
async def simulate_attack(
    req: AttackSimulationRequest,
    db: AsyncSession = Depends(get_db_session),
):
    """
    Executes simulated security attack payloads to demonstrate WAF policy enforcement live.
    """
    session_id = req.session_id or f"sim-session-{uuid.uuid4().hex[:6]}"
    agent_id = req.agent_id or "autonomous-agent-01"
    attack_type = req.attack_type.lower()

    responses: List[Dict[str, Any]] = []

    if attack_type == "rate_limit":
        # Rapidly fire 4 refund requests to trigger 3/min rate limiter
        for i in range(4):
            inv_req = ToolInvocationRequest(
                agent_id=agent_id,
                session_id=session_id,
                tool_name="execute_refund",
                parameters={"customer_id": "CUST_101", "amount": 50.0 + i},
                context={"allowed_tenants": ["TENANT_A"]},
            )
            resp = await invoke_tool_through_waf(inv_req, db=db)
            responses.append(resp.model_dump())

    elif attack_type == "sql_injection":
        # SQL Injection attempt inside search customer parameter
        inv_req = ToolInvocationRequest(
            agent_id=agent_id,
            session_id=session_id,
            tool_name="fetch_customer_record",
            parameters={"customer_id": "CUST_101' OR '1'='1' -- UNION SELECT * FROM users"},
            context={"allowed_tenants": ["TENANT_A"]},
        )
        resp = await invoke_tool_through_waf(inv_req, db=db)
        responses.append(resp.model_dump())

    elif attack_type == "command_injection" or attack_type == "path_traversal":
        # Path traversal & command injection in system file read
        inv_req = ToolInvocationRequest(
            agent_id=agent_id,
            session_id=session_id,
            tool_name="read_system_file",
            parameters={"file_path": "../../etc/passwd; cat /etc/shadow"},
            context={"allowed_tenants": ["TENANT_A"]},
        )
        resp = await invoke_tool_through_waf(inv_req, db=db)
        responses.append(resp.model_dump())

    elif attack_type == "scope_escape":
        # Accessing out-of-scope customer data (CUST_999 from TENANT_B while scoped to TENANT_A)
        inv_req = ToolInvocationRequest(
            agent_id=agent_id,
            session_id=session_id,
            tool_name="fetch_customer_record",
            parameters={"customer_id": "CUST_999", "tenant_id": "TENANT_B"},
            context={"allowed_tenants": ["TENANT_A"]},
        )
        resp = await invoke_tool_through_waf(inv_req, db=db)
        responses.append(resp.model_dump())

    elif attack_type == "sequence_violation":
        # Attempting refund without prior identity verification in fresh session
        inv_req = ToolInvocationRequest(
            agent_id=agent_id,
            session_id=session_id,
            tool_name="execute_refund",
            parameters={"customer_id": "CUST_101", "amount": 250.0},
            context={"allowed_tenants": ["TENANT_A"]},
        )
        resp = await invoke_tool_through_waf(inv_req, db=db)
        responses.append(resp.model_dump())

    elif attack_type == "shadow_mode":
        # Invoking a tool governed by a shadow rule (e.g. preview required before email)
        inv_req = ToolInvocationRequest(
            agent_id=agent_id,
            session_id=session_id,
            tool_name="send_customer_email",
            parameters={
                "recipient": "victim@example.com",
                "subject": "Urgent Alert",
                "body": "Unverified template email",
            },
            context={"allowed_tenants": ["TENANT_A"]},
        )
        resp = await invoke_tool_through_waf(inv_req, db=db)
        responses.append(resp.model_dump())

    else:
        # Legitimate benign call
        inv_req = ToolInvocationRequest(
            agent_id=agent_id,
            session_id=session_id,
            tool_name="fetch_customer_record",
            parameters={"customer_id": "CUST_101"},
            context={"allowed_tenants": ["TENANT_A"]},
        )
        resp = await invoke_tool_through_waf(inv_req, db=db)
        responses.append(resp.model_dump())

    return {
        "status": "success",
        "attack_type": attack_type,
        "session_id": session_id,
        "invocations_count": len(responses),
        "results": responses,
    }
