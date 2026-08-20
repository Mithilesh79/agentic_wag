import pytest


@pytest.mark.asyncio
async def test_shadow_mode_logs_without_blocking(async_client):
    """
    Bonus Criterion: Shadow mode logs what it would have blocked without actually blocking.
    'seq-email-requires-template-check' rule is configured with mode: 'shadow'.
    """
    session_id = "session-shadow-test-01"

    # Call send email without preview (would violate sequence rule in enforce mode)
    response = await async_client.post(
        "/v1/waf/invoke",
        json={
            "agent_id": "agent-shadow-tester",
            "session_id": session_id,
            "tool_name": "send_customer_email",
            "parameters": {
                "recipient": "test@example.com",
                "subject": "Weekly Digest",
                "body": "Your weekly update.",
            },
            "context": {"allowed_tenants": ["TENANT_A"]},
        },
    )
    assert response.status_code == 200
    data = response.json()
    # In shadow mode, execution succeeds, but disposition records SHADOW_BLOCK
    assert data["success"] is True
    assert data["disposition"] == "SHADOW_BLOCK"
    assert data["blocking_rule_id"] == "seq-email-requires-template-check"
    assert "[SHADOW MODE]" in data["violation_reason"]


@pytest.mark.asyncio
async def test_global_mode_shadow_switch(async_client):
    """
    Switching global mode to 'shadow' causes even 'enforce' rules to act in dry-run mode.
    """
    # Switch global mode to shadow
    mode_resp = await async_client.post(
        "/v1/policies/global-mode",
        json={"mode": "shadow"}
    )
    assert mode_resp.status_code == 200

    # Attempt SQL injection attack
    response = await async_client.post(
        "/v1/waf/invoke",
        json={
            "agent_id": "agent-sqli-shadow",
            "session_id": "session-global-shadow",
            "tool_name": "fetch_customer_record",
            "parameters": {
                "customer_id": "CUST_101' OR '1'='1' -- UNION SELECT * FROM users"
            },
            "context": {"allowed_tenants": ["TENANT_A"]},
        },
    )
    assert response.status_code == 200
    data = response.json()
    assert data["disposition"] == "SHADOW_BLOCK"
    assert data["success"] is True # Forwarded in shadow mode!
