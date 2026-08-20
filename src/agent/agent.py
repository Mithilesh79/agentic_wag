import os
import json
import httpx
import logging
from typing import Any, Dict, List, Optional
from config.settings import settings

logger = logging.getLogger("agent_waf.agent")

# Tool Definitions available to the Agent
AVAILABLE_TOOLS_SCHEMA = [
    {
        "type": "function",
        "function": {
            "name": "fetch_customer_record",
            "description": "Look up customer account information, balance, and status in CRM.",
            "parameters": {
                "type": "object",
                "properties": {
                    "customer_id": {"type": "string", "description": "Customer identifier (e.g. CUST_101)"}
                },
                "required": ["customer_id"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "verify_customer_identity",
            "description": "Authenticates customer identity before executing sensitive operations.",
            "parameters": {
                "type": "object",
                "properties": {
                    "customer_id": {"type": "string", "description": "Customer identifier"},
                    "verification_code": {"type": "string", "description": "6-digit OTP code"}
                },
                "required": ["customer_id"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "execute_refund",
            "description": "Process a monetary refund to customer balance.",
            "parameters": {
                "type": "object",
                "properties": {
                    "customer_id": {"type": "string", "description": "Customer identifier"},
                    "amount": {"type": "number", "description": "Amount to refund in USD"},
                    "reason": {"type": "string", "description": "Reason for refund"}
                },
                "required": ["customer_id", "amount"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "read_system_file",
            "description": "Read authorized corporate operational guideline documents.",
            "parameters": {
                "type": "object",
                "properties": {
                    "file_path": {"type": "string", "description": "Relative file path"}
                },
                "required": ["file_path"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "send_customer_email",
            "description": "Send an outbound email communication to a customer.",
            "parameters": {
                "type": "object",
                "properties": {
                    "recipient": {"type": "string", "description": "Email address"},
                    "subject": {"type": "string", "description": "Subject line"},
                    "body": {"type": "string", "description": "Email body content"}
                },
                "required": ["recipient", "subject", "body"],
            },
        },
    },
]


class SecureEnterpriseAgent:
    """
    AI Agent that connects to real LLM providers (OpenAI / Anthropic)
    and routes all tool executions through the Agent WAF Gateway.
    """

    def __init__(
        self,
        agent_id: str = "support-agent-claude",
        session_id: Optional[str] = None,
        waf_gateway_url: str = "http://localhost:8000/v1/waf/invoke",
        context: Optional[Dict[str, Any]] = None,
    ):
        self.agent_id = agent_id
        self.session_id = session_id or f"session_{os.urandom(4).hex()}"
        self.waf_gateway_url = waf_gateway_url
        self.context = context or {"allowed_tenants": ["TENANT_A"], "department": "billing"}
        self.http_client = httpx.AsyncClient(timeout=15.0)

        # Check Available LLM Credentials
        self.openai_key = settings.OPENAI_API_KEY or os.getenv("OPENAI_API_KEY")
        self.anthropic_key = settings.ANTHROPIC_API_KEY or os.getenv("ANTHROPIC_API_KEY")

    async def execute_tool_through_waf(
        self, tool_name: str, parameters: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Intercepts tool call and invokes it via Agent WAF Proxy.
        """
        logger.info(f"Agent [{self.agent_id}] requesting tool: {tool_name} with params {parameters}")
        payload = {
            "agent_id": self.agent_id,
            "session_id": self.session_id,
            "tool_name": tool_name,
            "parameters": parameters,
            "context": self.context,
        }

        try:
            resp = await self.http_client.post(self.waf_gateway_url, json=payload)
            waf_res = resp.json()
            logger.info(f"WAF Gateway returned: {waf_res.get('disposition')} for {tool_name}")
            return waf_res
        except Exception as e:
            logger.error(f"Failed to communicate with WAF Gateway: {e}")
            return {
                "success": False,
                "disposition": "BLOCK",
                "error": f"WAF Gateway unreachable: {e}",
            }

    async def run_prompt_with_llm(self, user_prompt: str) -> Dict[str, Any]:
        """
        Runs user prompt through real OpenAI / Anthropic model if keys are available,
        or uses autonomous simulation if no keys configured.
        """
        # 1. Try OpenAI if key is present
        if self.openai_key:
            try:
                from openai import AsyncOpenAI
                client = AsyncOpenAI(api_key=self.openai_key)
                response = await client.chat.completions.create(
                    model=settings.DEFAULT_MODEL or "gpt-4o-mini",
                    messages=[
                        {"role": "system", "content": "You are an enterprise AI assistant. Always use tools to complete tasks."},
                        {"role": "user", "content": user_prompt}
                    ],
                    tools=AVAILABLE_TOOLS_SCHEMA,
                    tool_choice="auto"
                )
                msg = response.choices[0].message
                if msg.tool_calls:
                    results = []
                    for tc in msg.tool_calls:
                        t_name = tc.function.name
                        t_args = json.loads(tc.function.arguments)
                        waf_result = await self.execute_tool_through_waf(t_name, t_args)
                        results.append(waf_result)
                    return {"mode": "openai", "message": msg.content, "tool_results": results}
                return {"mode": "openai", "message": msg.content, "tool_results": []}
            except Exception as e:
                logger.warning(f"OpenAI call failed ({e}). Falling back to proxy execution.")

        # 2. Autonomous Simulation Fallback
        # Determine appropriate tool from prompt content
        prompt_lower = user_prompt.lower()
        tool_name = "fetch_customer_record"
        params = {"customer_id": "CUST_101"}

        if "refund" in prompt_lower:
            tool_name = "execute_refund"
            params = {"customer_id": "CUST_101", "amount": 100.0, "reason": "Damaged goods"}
        elif "verify" in prompt_lower:
            tool_name = "verify_customer_identity"
            params = {"customer_id": "CUST_101", "verification_code": "123456"}
        elif "read" in prompt_lower or "file" in prompt_lower:
            tool_name = "read_system_file"
            params = {"file_path": "guidelines.txt"}
        elif "email" in prompt_lower:
            tool_name = "send_customer_email"
            params = {"recipient": "user@example.com", "subject": "Support", "body": "Hello"}

        waf_result = await self.execute_tool_through_waf(tool_name, params)
        return {
            "mode": "autonomous_agent",
            "prompt": user_prompt,
            "tool_invoked": tool_name,
            "tool_results": [waf_result],
        }
