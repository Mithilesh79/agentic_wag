import pytest


@pytest.mark.asyncio
async def test_health_check_endpoint(async_client):
    response = await async_client.get("/healthz")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "healthy"
    assert data["active_rules_count"] > 0


@pytest.mark.asyncio
async def test_audit_logs_and_metrics(async_client):
    # Perform a few test calls
    await async_client.post(
        "/v1/waf/invoke",
        json={
            "agent_id": "metrics-agent",
            "session_id": "metrics-session",
            "tool_name": "fetch_customer_record",
            "parameters": {"customer_id": "CUST_101"},
            "context": {"allowed_tenants": ["TENANT_A"]},
        },
    )

    # Check metrics
    metrics_res = await async_client.get("/v1/audit/metrics")
    assert metrics_res.status_code == 200
    metrics_data = metrics_res.json()
    assert metrics_data["total_invocations"] >= 1

    # Check logs
    logs_res = await async_client.get("/v1/audit/logs?limit=10")
    assert logs_res.status_code == 200
    logs_data = logs_res.json()
    assert len(logs_data["logs"]) >= 1


@pytest.mark.asyncio
async def test_attack_simulator_endpoint(async_client):
    response = await async_client.post(
        "/v1/simulate/attack",
        json={"attack_type": "sql_injection"}
    )
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "success"
    assert data["results"][0]["disposition"] == "BLOCK"
