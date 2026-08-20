import pytest


@pytest.mark.asyncio
async def test_rate_limit_enforcement(async_client):
    """
    Success Criterion 1: Rate limit fires correctly after N calls within the window.
    'execute_refund' rule allows max 3 calls per 60s window.
    """
    session_id = "test-session-ratelimit"
    agent_id = "agent-rl-01"

    # Satisfy sequence prerequisite first
    await async_client.post(
        "/v1/waf/invoke",
        json={
            "agent_id": agent_id,
            "session_id": session_id,
            "tool_name": "verify_customer_identity",
            "parameters": {"customer_id": "CUST_101"},
            "context": {"allowed_tenants": ["TENANT_A"]},
        },
    )

    # Call 1: Allowed
    resp1 = await async_client.post(
        "/v1/waf/invoke",
        json={
            "agent_id": agent_id,
            "session_id": session_id,
            "tool_name": "execute_refund",
            "parameters": {"customer_id": "CUST_101", "amount": 10.0},
            "context": {"allowed_tenants": ["TENANT_A"]},
        },
    )
    assert resp1.status_code == 200
    assert resp1.json()["disposition"] == "ALLOW"

    # Call 2: Allowed
    resp2 = await async_client.post(
        "/v1/waf/invoke",
        json={
            "agent_id": agent_id,
            "session_id": session_id,
            "tool_name": "execute_refund",
            "parameters": {"customer_id": "CUST_101", "amount": 20.0},
            "context": {"allowed_tenants": ["TENANT_A"]},
        },
    )
    assert resp2.status_code == 200
    assert resp2.json()["disposition"] == "ALLOW"

    # Call 3: Allowed
    resp3 = await async_client.post(
        "/v1/waf/invoke",
        json={
            "agent_id": agent_id,
            "session_id": session_id,
            "tool_name": "execute_refund",
            "parameters": {"customer_id": "CUST_101", "amount": 30.0},
            "context": {"allowed_tenants": ["TENANT_A"]},
        },
    )
    assert resp3.status_code == 200
    assert resp3.json()["disposition"] == "ALLOW"

    # Call 4: Blocked by Rate Limiter!
    resp4 = await async_client.post(
        "/v1/waf/invoke",
        json={
            "agent_id": agent_id,
            "session_id": session_id,
            "tool_name": "execute_refund",
            "parameters": {"customer_id": "CUST_101", "amount": 40.0},
            "context": {"allowed_tenants": ["TENANT_A"]},
        },
    )
    assert resp4.status_code == 200 # WAF response payload returned with BLOCK disposition
    data = resp4.json()
    assert data["disposition"] == "BLOCK"
    assert data["blocking_rule_id"] == "rate-limit-refunds"
    assert "Rate limit exceeded" in data["violation_reason"]
