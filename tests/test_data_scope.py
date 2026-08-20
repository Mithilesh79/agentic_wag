import pytest


@pytest.mark.asyncio
async def test_data_scope_tenant_isolation_blocked(async_client):
    """
    Success Criterion 3: Out-of-scope data access is blocked.
    """
    # Agent is scoped only to TENANT_A, attempts to query TENANT_B customer
    response = await async_client.post(
        "/v1/waf/invoke",
        json={
            "agent_id": "agent-scope-tester",
            "session_id": "session-scope-test",
            "tool_name": "fetch_customer_record",
            "parameters": {
                "customer_id": "CUST_999",
                "tenant_id": "TENANT_B",
            },
            "context": {"allowed_tenants": ["TENANT_A"]},
        },
    )
    assert response.status_code == 200
    data = response.json()
    assert data["disposition"] == "BLOCK"
    assert data["blocking_rule_id"] == "scope-tenant-isolation"
    assert "outside the agent's authorized allowed_tenants scope" in data["violation_reason"]


@pytest.mark.asyncio
async def test_data_scope_allowed_when_within_scope(async_client):
    """
    Verifies that requests strictly within the declared scope are permitted.
    """
    response = await async_client.post(
        "/v1/waf/invoke",
        json={
            "agent_id": "agent-scope-tester",
            "session_id": "session-scope-allowed-test",
            "tool_name": "fetch_customer_record",
            "parameters": {
                "customer_id": "CUST_101",
                "tenant_id": "TENANT_A",
            },
            "context": {"allowed_tenants": ["TENANT_A", "CUST_101"]},
        },
    )
    assert response.status_code == 200
    data = response.json()
    assert data["disposition"] == "ALLOW"
