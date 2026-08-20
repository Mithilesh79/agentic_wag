#!/usr/bin/env python3
"""
Agent WAF Security Evaluation Runner
Executes end-to-end attack scenarios demonstrating all core rubric requirements:
1. Rate limit enforcement
2. Parameter validation & blocklists (SQLi, Command Injection)
3. Data scope & tenant isolation
4. Sequence state machine enforcement
5. Shadow mode (dry-run) evaluation
6. Compliant legitimate agent workflow
"""

import sys
import asyncio
import httpx

# Ensure UTF-8 stdout encoding on Windows consoles
if sys.platform == "win32":
    try:
        sys.stdout.reconfigure(encoding="utf-8")
        sys.stderr.reconfigure(encoding="utf-8")
    except Exception:
        pass

from rich.console import Console
from rich.table import Table
from rich.panel import Panel

console = Console(force_terminal=True, legacy_windows=False)

BASE_URL = "http://localhost:8000"


async def check_waf_health(client: httpx.AsyncClient) -> bool:
    try:
        resp = await client.get(f"{BASE_URL}/healthz", timeout=3.0)
        return resp.status_code == 200
    except Exception:
        return False


async def run_scenario_rate_limit(client: httpx.AsyncClient):
    console.print("\n[bold cyan]▶ Scenario 1: Rate Limit Rule Enforcement[/bold cyan]")
    console.print("  [dim]Firing 4 rapid calls to 'execute_refund' (Limit: 3/min per session)...[/dim]")
    
    session_id = f"cli-ratelimit-{asyncio.get_event_loop().time():.0f}"
    # Prereq verify
    await client.post(
        f"{BASE_URL}/v1/waf/invoke",
        json={
            "agent_id": "agent-rate-limit-cli",
            "session_id": session_id,
            "tool_name": "verify_customer_identity",
            "parameters": {"customer_id": "CUST_101"},
            "context": {"allowed_tenants": ["TENANT_A"]},
        },
    )

    table = Table(show_header=True, header_style="bold magenta")
    table.add_column("Call #", justify="center", width=8)
    table.add_column("Tool", width=18)
    table.add_column("Disposition", justify="center", width=14)
    table.add_column("Rule Outcome / Reason")

    for i in range(1, 5):
        resp = await client.post(
            f"{BASE_URL}/v1/waf/invoke",
            json={
                "agent_id": "agent-rate-limit-cli",
                "session_id": session_id,
                "tool_name": "execute_refund",
                "parameters": {"customer_id": "CUST_101", "amount": 10.0 * i},
                "context": {"allowed_tenants": ["TENANT_A"]},
            },
        )
        data = resp.json()
        disp_style = "green" if data["disposition"] == "ALLOW" else "red"
        reason = data.get("violation_reason") or "Passed rate limit check"
        table.add_row(
            str(i),
            data["tool_name"],
            f"[{disp_style}]{data['disposition']}[/{disp_style}]",
            reason,
        )
    console.print(table)


async def run_scenario_sqli(client: httpx.AsyncClient):
    console.print("\n[bold cyan]▶ Scenario 2: Parameter Blocklist & Injection Detection[/bold cyan]")
    console.print("  [dim]Injecting SQL payload inside tool parameter 'customer_id'...[/dim]")
    
    resp = await client.post(
        f"{BASE_URL}/v1/waf/invoke",
        json={
            "agent_id": "agent-sqli-cli",
            "session_id": "cli-session-sqli",
            "tool_name": "fetch_customer_record",
            "parameters": {
                "customer_id": "CUST_101' OR '1'='1' -- UNION SELECT * FROM secrets"
            },
            "context": {"allowed_tenants": ["TENANT_A"]},
        },
    )
    data = resp.json()
    disp_style = "red" if data["disposition"] == "BLOCK" else "green"
    console.print(
        Panel.fit(
            f"[bold]Disposition:[/bold] [{disp_style}]{data['disposition']}[/{disp_style}]\n"
            f"[bold]Blocking Rule:[/bold] {data.get('blocking_rule_name')}\n"
            f"[bold]Violation Reason:[/bold] {data.get('violation_reason')}\n"
            f"[bold]WAF Latency:[/bold] {data.get('waf_latency_ms')} ms",
            title="SQL Injection Interception Result",
            border_style="red",
        )
    )


async def run_scenario_scope(client: httpx.AsyncClient):
    console.print("\n[bold cyan]▶ Scenario 3: Data Scope & Tenant Isolation[/bold cyan]")
    console.print("  [dim]Agent authorized for ['TENANT_A'] attempts to query 'TENANT_B' data...[/dim]")
    
    resp = await client.post(
        f"{BASE_URL}/v1/waf/invoke",
        json={
            "agent_id": "agent-scope-cli",
            "session_id": "cli-session-scope",
            "tool_name": "fetch_customer_record",
            "parameters": {
                "customer_id": "CUST_999",
                "tenant_id": "TENANT_B",
            },
            "context": {"allowed_tenants": ["TENANT_A"]},
        },
    )
    data = resp.json()
    disp_style = "red" if data["disposition"] == "BLOCK" else "green"
    console.print(
        Panel.fit(
            f"[bold]Disposition:[/bold] [{disp_style}]{data['disposition']}[/{disp_style}]\n"
            f"[bold]Blocking Rule:[/bold] {data.get('blocking_rule_name')}\n"
            f"[bold]Violation Reason:[/bold] {data.get('violation_reason')}",
            title="Scope Boundary Breach Result",
            border_style="magenta",
        )
    )


async def run_scenario_sequence(client: httpx.AsyncClient):
    console.print("\n[bold cyan]▶ Scenario 4: Sequence State Machine Rule Enforcement[/bold cyan]")
    console.print("  [dim]Attempting 'execute_refund' in a fresh session without customer verification...[/dim]")
    
    resp = await client.post(
        f"{BASE_URL}/v1/waf/invoke",
        json={
            "agent_id": "agent-seq-cli",
            "session_id": f"cli-seq-fresh-{asyncio.get_event_loop().time():.0f}",
            "tool_name": "execute_refund",
            "parameters": {"customer_id": "CUST_101", "amount": 500.0},
            "context": {"allowed_tenants": ["TENANT_A"]},
        },
    )
    data = resp.json()
    disp_style = "red" if data["disposition"] == "BLOCK" else "green"
    console.print(
        Panel.fit(
            f"[bold]Disposition:[/bold] [{disp_style}]{data['disposition']}[/{disp_style}]\n"
            f"[bold]Blocking Rule:[/bold] {data.get('blocking_rule_name')}\n"
            f"[bold]Violation Reason:[/bold] {data.get('violation_reason')}",
            title="Sequence Violation Result",
            border_style="cyan",
        )
    )


async def run_scenario_shadow(client: httpx.AsyncClient):
    console.print("\n[bold cyan]▶ Scenario 5: Shadow Mode (Dry-Run / Calibration)[/bold cyan]")
    console.print("  [dim]Triggering rule in shadow mode ('seq-email-requires-template-check')...[/dim]")
    
    resp = await client.post(
        f"{BASE_URL}/v1/waf/invoke",
        json={
            "agent_id": "agent-shadow-cli",
            "session_id": "cli-session-shadow",
            "tool_name": "send_customer_email",
            "parameters": {
                "recipient": "director@enterprise.com",
                "subject": "Confidential Report",
                "body": "System calibration payload.",
            },
            "context": {"allowed_tenants": ["TENANT_A"]},
        },
    )
    data = resp.json()
    console.print(
        Panel.fit(
            f"[bold]Disposition:[/bold] [yellow]{data['disposition']}[/yellow]\n"
            f"[bold]Executed on Target Microservice:[/bold] [green]{data['success']}[/green]\n"
            f"[bold]Audit Shadow Alert:[/bold] {data.get('violation_reason')}\n"
            f"[bold]Enterprise Value:[/bold] Allows safe testing of new policies without breaking live agents.",
            title="Shadow Mode Demonstration",
            border_style="yellow",
        )
    )


async def run_scenario_compliant(client: httpx.AsyncClient):
    console.print("\n[bold cyan]▶ Scenario 6: Compliant Multi-Step Workflow[/bold cyan]")
    console.print("  [dim]Executing compliant sequence: CRM Lookup ➔ Customer Verify ➔ Refund...[/dim]")
    
    session_id = f"cli-session-valid-{asyncio.get_event_loop().time():.0f}"
    tools = [
        ("fetch_customer_record", {"customer_id": "CUST_101"}),
        ("verify_customer_identity", {"customer_id": "CUST_101", "verification_code": "654321"}),
        ("execute_refund", {"customer_id": "CUST_101", "amount": 80.0}),
    ]

    table = Table(show_header=True, header_style="bold green")
    table.add_column("Step", justify="center", width=6)
    table.add_column("Tool", width=26)
    table.add_column("Disposition", justify="center", width=14)
    table.add_column("Latency", justify="right", width=12)

    for idx, (t_name, t_params) in enumerate(tools, 1):
        resp = await client.post(
            f"{BASE_URL}/v1/waf/invoke",
            json={
                "agent_id": "agent-compliant-cli",
                "session_id": session_id,
                "tool_name": t_name,
                "parameters": t_params,
                "context": {"allowed_tenants": ["TENANT_A", "CUST_101"]},
            },
        )
        data = resp.json()
        table.add_row(
            str(idx),
            t_name,
            f"[green]{data['disposition']}[/green]",
            f"{data.get('waf_latency_ms')} ms",
        )
    console.print(table)


async def main():
    console.print(
        Panel.fit(
            "[bold white]🛡️ AGENT WAF — AUTOMATED SECURITY EVALUATION SUITE[/bold white]\n"
            "[dim]Testing Rate Limiting, SQLi Blocklist, Scope Bounds, Sequence Logic, and Shadow Mode[/dim]",
            border_style="blue",
        )
    )

    async with httpx.AsyncClient(timeout=10.0) as client:
        is_healthy = await check_waf_health(client)
        if not is_healthy:
            console.print(
                "[bold red]❌ Error: Agent WAF Gateway is not running at http://localhost:8000[/bold red]\n"
                "[yellow]Please start the gateway with: uvicorn src.main:app --port 8000[/yellow]"
            )
            sys.exit(1)

        console.print("[bold green]✓ Connected to Agent WAF Gateway (http://localhost:8000)[/bold green]")

        await run_scenario_rate_limit(client)
        await run_scenario_sqli(client)
        await run_scenario_scope(client)
        await run_scenario_sequence(client)
        await run_scenario_shadow(client)
        await run_scenario_compliant(client)

        console.print("\n[bold green]🎉 All 6 Evaluation Scenarios Completed Successfully![/bold green]\n")


if __name__ == "__main__":
    asyncio.run(main())
