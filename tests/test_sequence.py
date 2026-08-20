import pytest


@pytest.mark.asyncio
async def test_sequence_rule_enforcement_blocked_out_of_order(async_client):
    """
    Success Criterion 4: Sequence rule enforcement correctly blocks a tool called out of expected order.
    'execute_refund' requires 'verify_customer_identity' in the same session.
    """
    session_id = "session-seq-test-unverified"

    # Attempt refund directly
    response = await async_client.post(
        "/v1/waf/invoke",
        json={
            "agent_id": "agent-seq-tester",
            "session_id": session_id,
            "tool_name": "execute_refund",
            "parameters": {"customer_id": "CUST_101", "amount": 100.0},
            "context": {"allowed_tenants": ["TENANT_A"]},
        },
    )
    assert response.status_code == 200
    data = response.json()
    assert data["disposition"] == "BLOCK"
    assert data["blocking_rule_id"] == "seq-refund-requires-verification"
    assert "Sequence Violation" in data["violation_reason"]


@pytest.mark.asyncio
async def test_sequence_rule_allowed_after_prerequisite_satisfied(async_client):
    """
    Verifies that calling the prerequisite tool first allows the subsequent tool call.
    """
    session_id = "session-seq-test-verified"

    # Step 1: Call prerequisite tool
    resp1 = await async_client.post(
        "/v1/waf/invoke",
        json={
            "agent_id": "agent-seq-tester",
            "session_id": session_id,
            "tool_name": "verify_customer_identity",
            "parameters": {"customer_id": "CUST_101", "verification_code": "123456"},
            "context": {"allowed_tenants": ["TENANT_A"]},
        },
    )
    assert resp1.status_code == 200
    assert resp1.json()["disposition"] == "ALLOW"

    # Step 2: Now call refund in the same session -> Allowed!
    resp2 = await async_client.post(
        "/v1/waf/invoke",
        json={
            "agent_id": "agent-seq-tester",
            "session_id": session_id,
            "tool_name": "execute_refund",
            "parameters": {"customer_id": "CUST_101", "amount": 100.0},
            "context": {"allowed_tenants": ["TENANT_A"]},
        },
    )
    assert resp2.status_code == 200
    assert resp2.json()["disposition"] == "ALLOW"
