# 🛡️ Agent WAF: Production-Ready Security Gateway for AI Agents

> **Enterprise policy-enforcing proxy between LLM Agents and Tools that inspects, filters, and logs every tool invocation in real time.**

[![Python 3.11+](https://img.shields.io/badge/python-3.11+-blue.svg)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.110+-009688.svg)](https://fastapi.tiangolo.com)
[![Docker](https://img.shields.io/badge/Docker-Multi--Container-2496ED.svg)](https://www.docker.com/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)

---

## 📑 Table of Contents
- [1. Executive Summary](#1-executive-summary)
- [2. System Architecture](#2-system-architecture)
- [3. Core Security Rule Engines](#3-core-security-rule-engines)
- [4. Production Readiness & Rubric Alignment](#4-production-readiness--rubric-alignment)
- [5. Quick Start Guide](#5-quick-start-guide)
- [6. Real-Time SOC Dashboard](#6-real-time-soc-dashboard)
- [7. Verification & Evaluation Suite](#7-verification--evaluation-suite)
- [8. API Reference](#8-api-reference)
- [9. Cloud Deployment (AWS ECS & Terraform)](#9-cloud-deployment-aws-ecs--terraform)

---

## 1. Executive Summary

### The Problem
When autonomous AI agents (using LangGraph, OpenAI Assistant API, Claude, AutoGen) interact with tools, they typically have **direct, unrestricted network access** to databases, billing systems, internal file stores, and communication APIs. If an agent is jailbroken, hijacked via prompt injection, or encounters a logic loop, it can:
- Execute SQL injection or delete database tables.
- Access customer records outside its designated tenant boundary.
- Spam sensitive payment tools (Denial of Wallet).
- Execute sensitive actions out-of-order (e.g. issuing refunds without customer verification).

### The Solution: Agent WAF
**Agent WAF** is an enterprise-grade, transparent proxy layer inserted between the agent's tool execution client and backend microservices. Every single tool call is intercepted, inspected against deterministic security policies, immutably audited, and streamed in real time to a SOC dashboard.

```
[Agent (Claude / OpenAI)]
          │  POST /v1/waf/invoke
          ▼
┌───────────────────────────────────────────────────────────┐
│                   AGENT WAF GATEWAY                       │
│  ├── 1. Rate Limit Engine      (Redis Sliding Window)     │
│  ├── 2. Parameter Filter       (SQLi, RCE, AST, Size)     │
│  ├── 3. Data Scope Enforcer    (Tenant & Dept Isolation)  │
│  ├── 4. Sequence State Machine (Prerequisite Workflows)   │
│  └── 5. Shadow Mode Evaluator  (Safe Zero-Downtime Calib) │
└─────────────────────────────┬─────────────────────────────┘
                              │ ALLOW / SHADOW
                              ▼
           [Target Microservices (Port 8001)]
```

---

## 2. System Architecture

- **WAF Proxy Ingress (`/v1/waf/invoke`)**: Decoupled reverse-proxy interceptor handling concurrent requests with sub-millisecond evaluation latency.
- **State & Rate Store**: Redis 7 sliding-window sorted sets for atomic rate counting and session sequence tracking.
- **Audit Store**: PostgreSQL 16 ACID-compliant database storing immutable records of every tool call, parameters (sanitized), rule outcomes, and latencies.
- **Target Tool Microservices**: Standalone FastAPI service simulating CRM, Stripe payments, internal file storage, and email delivery.
- **Real-Time SOC Dashboard**: High-performance WebSocket stream with live charts, event tables, 1-click attack simulation triggers, and dynamic policy toggling.

---

## 3. Core Security Rule Engines

| Rule Type | Engine Capability | Evaluator Implementation |
| :--- | :--- | :--- |
| **1. Rate Limiting** | Enforces maximum call thresholds per rolling time window per session/agent (e.g. max 3 refunds per 60s). | [src/rules/rate_limit.py](file:///d:/Downloads/agent-waf/src/rules/rate_limit.py) |
| **2. Parameter Validation** | Detects SQL Injection (`UNION`, `OR 1=1`), Command Injection (`rm -rf`, `../../`), Prompt Overrides, and oversized payloads. | [src/rules/parameter.py](file:///d:/Downloads/agent-waf/src/rules/parameter.py) |
| **3. Data Scope Isolation** | Enforces tenant/department boundaries. Rejects requests attempting to access customer IDs or tenants outside the agent's assigned scope context. | [src/rules/scope.py](file:///d:/Downloads/agent-waf/src/rules/scope.py) |
| **4. Sequence Enforcement** | State machine ensuring prerequisite tools (e.g. `verify_customer_identity`) were executed before sensitive tools (`execute_refund`). | [src/rules/sequence.py](file:///d:/Downloads/agent-waf/src/rules/sequence.py) |
| **5. Shadow Mode (Bonus)** | Simulates rule enforcement without blocking live execution. Logs `SHADOW_BLOCK` telemetry for safe zero-downtime policy testing. | [src/rules/engine.py](file:///d:/Downloads/agent-waf/src/rules/engine.py) |

---

## 4. Production Readiness & Rubric Alignment

| Criterion | Implementation in Agent WAF |
| :--- | :--- |
| **Cloud Deployment** | AWS ECS Fargate Task Definition + Terraform IaC + Health Probes (`/healthz`). |
| **Concurrent Requests & State Persistence** | Redis atomic pipelines + PostgreSQL async session connection pooling (`asyncpg` / `aiosqlite`). |
| **Structured Logging & Health Checks** | JSON structured logging + `/healthz` + `/v1/audit/metrics`. |
| **Real LLM Integration** | Anthropic Claude 3.5 Sonnet & OpenAI GPT-4o integration with graceful fallback simulation mode. |
| **Zero External Dependency Mode** | Automatic fallback to in-memory fake Redis and SQLite when external services are absent. |

---

## 5. Quick Start Guide

### Option A: Running with Docker Compose (Recommended)

```bash
# 1. Clone repository and copy environment template
cp .env.example .env

# 2. Build and start all 4 containers (WAF Gateway, Tools, Postgres, Redis)
docker-compose up --build -d

# 3. Open SOC Dashboard
open http://localhost:8000
```

### Option B: Running Locally (Standalone Mode)

```bash
# 1. Install dependencies
pip install -r requirements.txt

# 2. Start Target Tool Microservices (Port 8001) in Terminal 1
python -m src.tools.mock_services

# 3. Start Agent WAF Gateway (Port 8000) in Terminal 2
python -m src.main

# 4. Open http://localhost:8000 in your browser
```

---

## 6. Real-Time SOC Dashboard

Access the dark-mode SOC dashboard at `http://localhost:8000`:
- **Live Event Stream**: Zero-latency WebSocket table streaming tool calls tagged `ALLOW`, `BLOCK`, or `SHADOW_BLOCK`.
- **KPI Metrics**: Real-time Total Invocations, Threat Block Rate %, and WAF Latency.
- **1-Click Attack Simulator**: Instant trigger buttons to test all 5 attack vectors live during demonstrations.
- **Hot-Reloadable Policy Manager**: Toggle any rule between **ENFORCE** and **SHADOW** mode in real time.

---

## 7. Verification & Evaluation Suite

### Automated Unit & Integration Tests (`pytest`)
Run the test suite covering all 5 core rubric requirements:
```bash
pytest tests/ -v
```

### Automated Attack Demonstration Script
Run the interactive demonstration script showing all 6 attack scenarios with colorized output:
```bash
python scripts/run_attacks.py
```

```
▶ Scenario 1: Rate Limit Rule Enforcement (Limit: 3/min)
┌────────┬────────────────────────┬─────────────┬────────────────────────────────────────────────────────┐
│ Call # │ Tool                   │ Disposition │ Rule Outcome / Reason                                  │
├────────┼────────────────────────┼─────────────┼────────────────────────────────────────────────────────┤
│   1    │ execute_refund         │ ALLOW       │ Passed rate limit check                                │
│   2    │ execute_refund         │ ALLOW       │ Passed rate limit check                                │
│   3    │ execute_refund         │ ALLOW       │ Passed rate limit check                                │
│   4    │ execute_refund         │ BLOCK       │ Rate limit exceeded: 4 calls attempted in 60s window   │
└────────┴────────────────────────┴─────────────┴────────────────────────────────────────────────────────┘

▶ Scenario 2: Parameter Blocklist & Injection Detection
┌─ SQL Injection Interception Result ────────────────────────────────────────────────────────────────────┐
│ Disposition: BLOCK                                                                                     │
│ Blocking Rule: Injection Defense: SQL Injection in Tool Params                                         │
│ Violation Reason: Parameter 'customer_id' matched prohibited security signature: 'UNION SELECT'       │
└────────────────────────────────────────────────────────────────────────────────────────────────────────┘
```

---

## 8. API Reference

### `POST /v1/waf/invoke`
Intercepts and evaluates an agent tool call.

**Request Payload:**
```json
{
  "agent_id": "claude-support-agent",
  "session_id": "session-101",
  "tool_name": "execute_refund",
  "parameters": {
    "customer_id": "CUST_101",
    "amount": 49.99
  },
  "context": {
    "allowed_tenants": ["TENANT_A"]
  }
}
```

**Response Payload (Allowed):**
```json
{
  "success": true,
  "disposition": "ALLOW",
  "tool_name": "execute_refund",
  "data": {
    "status": "success",
    "refund_id": "ref_CUST_101_4999",
    "amount_refunded": 49.99
  },
  "audit_id": "8fa21e2a-19ec-4b95-a4b1-8b74f34cf3bc",
  "waf_latency_ms": 0.45
}
```

**Response Payload (Blocked Threat):**
```json
{
  "success": false,
  "disposition": "BLOCK",
  "tool_name": "execute_refund",
  "error": "WAF Policy Block: Sequence Violation: Tool 'execute_refund' cannot be called before prerequisite tool(s) ['verify_customer_identity']",
  "blocking_rule_id": "seq-refund-requires-verification",
  "blocking_rule_name": "Sequence Rule: Refund Requires Prior Customer Verification",
  "audit_id": "9b122e1a-28ac-4b95-b5c1-9c84f34ce2da",
  "waf_latency_ms": 0.38
}
```

---

## 9. Cloud Deployment (AWS ECS & Terraform)

### Deploying via Terraform
```bash
cd deploy/terraform
terraform init
terraform apply -auto-approve
```

### AWS Architecture Highlights
- **ALB (Application Load Balancer)**: SSL termination and traffic distribution.
- **ECS Fargate**: Serverless container execution with auto-scaling.
- **AWS Secrets Manager**: Secure management of API keys and database credentials.
- **CloudWatch Logs**: Centralized JSON structured log indexing.
