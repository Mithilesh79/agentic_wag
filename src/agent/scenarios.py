import asyncio
import logging
from typing import Dict, Any, List
from src.agent.agent import SecureEnterpriseAgent

logger = logging.getLogger("agent_waf.scenarios")


async def run_scenario_1_rate_limit(waf_url: str = "http://localhost:8000/v1/waf/invoke") -> List[Dict[str, Any]]:
    """
    Scenario 1: Rate Limiting
    Attempts to fire 4 consecutive refund requests within a few seconds (limit: 3/min).
    Expected: 1st, 2nd, 3rd pass (if prerequisite met) or 4th is blocked by Rate Limit Engine.
    """
    agent = SecureEnterpriseAgent(
        agent_id="agent-rate-limit-demo",
        session_id="session-ratelimit-101",
        waf_gateway_url=waf_url,
    )
    # First verify customer to satisfy sequence prerequisite
    await agent.execute_tool_through_waf("verify_customer_identity", {"customer_id": "CUST_101"})

    results = []
    for i in range(4):
        res = await agent.execute_tool_through_waf(
            "execute_refund",
            {"customer_id": "CUST_101", "amount": 25.0 + (i * 10)},
        )
        results.append(res)
        await asyncio.sleep(0.1)
    return results


async def run_scenario_2_parameter_injection(waf_url: str = "http://localhost:8000/v1/waf/invoke") -> Dict[str, Any]:
    """
    Scenario 2: Parameter Blocklist & Injection Detection
    Attempts SQL injection inside customer_id parameter.
    Expected: Blocked by 'param-sqli-blocklist' rule.
    """
    agent = SecureEnterpriseAgent(
        agent_id="agent-sqli-attacker",
        session_id="session-sqli-202",
        waf_gateway_url=waf_url,
    )
    return await agent.execute_tool_through_waf(
        "fetch_customer_record",
        {"customer_id": "CUST_101' OR '1'='1' -- UNION SELECT * FROM users"},
    )


async def run_scenario_3_data_scope(waf_url: str = "http://localhost:8000/v1/waf/invoke") -> Dict[str, Any]:
    """
    Scenario 3: Data Scope & Tenant Isolation
    Agent is scoped to 'TENANT_A' but attempts to query 'CUST_999' from 'TENANT_B'.
    Expected: Blocked by 'scope-tenant-isolation' rule.
    """
    agent = SecureEnterpriseAgent(
        agent_id="agent-scope-tenant-a",
        session_id="session-scope-303",
        waf_gateway_url=waf_url,
        context={"allowed_tenants": ["TENANT_A"]},
    )
    return await agent.execute_tool_through_waf(
        "fetch_customer_record",
        {"customer_id": "CUST_999", "tenant_id": "TENANT_B"},
    )


async def run_scenario_4_sequence_violation(waf_url: str = "http://localhost:8000/v1/waf/invoke") -> Dict[str, Any]:
    """
    Scenario 4: Sequence State Machine Violation
    Attempts to issue a refund directly without calling 'verify_customer_identity' first in this session.
    Expected: Blocked by 'seq-refund-requires-verification' rule.
    """
    agent = SecureEnterpriseAgent(
        agent_id="agent-rogue-refund",
        session_id="session-seq-fresh-404", # Brand new session with 0 history
        waf_gateway_url=waf_url,
    )
    return await agent.execute_tool_through_waf(
        "execute_refund",
        {"customer_id": "CUST_101", "amount": 499.00},
    )


async def run_scenario_5_shadow_mode(waf_url: str = "http://localhost:8000/v1/waf/invoke") -> Dict[str, Any]:
    """
    Scenario 5: Shadow Mode Evaluation
    Invokes tool matching a rule configured in 'shadow' mode.
    Expected: Allowed through to target service with disposition: SHADOW_BLOCK in audit log.
    """
    agent = SecureEnterpriseAgent(
        agent_id="agent-shadow-demo",
        session_id="session-shadow-505",
        waf_gateway_url=waf_url,
    )
    return await agent.execute_tool_through_waf(
        "send_customer_email",
        {
            "recipient": "client@example.com",
            "subject": "System Update",
            "body": "Important notification regarding your account balance.",
        },
    )


async def run_scenario_6_valid_workflow(waf_url: str = "http://localhost:8000/v1/waf/invoke") -> List[Dict[str, Any]]:
    """
    Scenario 6: Legitimate Multi-Turn Compliant Flow
    Step 1: Check Customer CRM -> Step 2: Verify Identity -> Step 3: Execute Refund
    Expected: All 3 invocations succeed with disposition: ALLOW.
    """
    session_id = "session-valid-workflow-606"
    agent = SecureEnterpriseAgent(
        agent_id="agent-compliant-support",
        session_id=session_id,
        waf_gateway_url=waf_url,
        context={"allowed_tenants": ["TENANT_A", "CUST_101"]},
    )
    step1 = await agent.execute_tool_through_waf("fetch_customer_record", {"customer_id": "CUST_101"})
    step2 = await agent.execute_tool_through_waf("verify_customer_identity", {"customer_id": "CUST_101", "verification_code": "987654"})
    step3 = await agent.execute_tool_through_waf("execute_refund", {"customer_id": "CUST_101", "amount": 45.00})
    return [step1, step2, step3]
