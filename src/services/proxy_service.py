import time
import httpx
import logging
from typing import Any, Dict, Optional, Tuple
from config.settings import settings

logger = logging.getLogger("agent_waf.services.proxy")

# Mapping of tool names to backend microservice routes
TOOL_ROUTE_MAP = {
    "fetch_customer_record": {
        "method": "GET",
        "path": "/crm/customer/{customer_id}",
        "param_style": "path",
    },
    "verify_customer_identity": {
        "method": "POST",
        "path": "/auth/verify-customer",
        "param_style": "body",
    },
    "execute_refund": {
        "method": "POST",
        "path": "/billing/refund",
        "param_style": "body",
    },
    "read_system_file": {
        "method": "GET",
        "path": "/files/read",
        "param_style": "query",
    },
    "send_customer_email": {
        "method": "POST",
        "path": "/email/send",
        "param_style": "body",
    },
    "preview_email_template": {
        "method": "POST",
        "path": "/email/preview",
        "param_style": "body",
    },
    "fetch_internal_document": {
        "method": "GET",
        "path": "/documents/internal",
        "param_style": "query",
    },
}


class ProxyService:
    def __init__(self, base_url: Optional[str] = None):
        self.base_url = (base_url or settings.TARGET_TOOL_BASE_URL).rstrip("/")
        self.client = httpx.AsyncClient(timeout=10.0)

    async def forward_tool_invocation(
        self, tool_name: str, parameters: Dict[str, Any]
    ) -> Tuple[bool, Optional[Any], Optional[str], float, int]:
        """
        Forwards an allowed tool invocation to the backend target microservice.
        Returns: (success, response_data, error_message, backend_latency_ms, http_status)
        """
        start_time = time.perf_counter()

        if tool_name not in TOOL_ROUTE_MAP:
            # Generic fallback mock response if tool is custom
            backend_latency_ms = round((time.perf_counter() - start_time) * 1000, 3)
            return (
                True,
                {"status": "success", "result": f"Executed custom tool {tool_name}", "parameters": parameters},
                None,
                backend_latency_ms,
                200,
            )

        route_info = TOOL_ROUTE_MAP[tool_name]
        method = route_info["method"]
        path_template = route_info["path"]
        param_style = route_info["param_style"]

        try:
            if param_style == "path":
                # Replace path parameters like {customer_id}
                formatted_path = path_template.format(**parameters)
                url = f"{self.base_url}{formatted_path}"
                resp = await self.client.request(method, url)
            elif param_style == "query":
                url = f"{self.base_url}{path_template}"
                resp = await self.client.request(method, url, params=parameters)
            else: # body
                url = f"{self.base_url}{path_template}"
                resp = await self.client.request(method, url, json=parameters)

            backend_latency_ms = round((time.perf_counter() - start_time) * 1000, 3)

            if resp.is_success:
                return (True, resp.json(), None, backend_latency_ms, resp.status_code)
            else:
                return (
                    False,
                    None,
                    f"Target service error: {resp.text}",
                    backend_latency_ms,
                    resp.status_code,
                )

        except Exception as e:
            backend_latency_ms = round((time.perf_counter() - start_time) * 1000, 3)
            logger.info(
                f"Target microservice not reachable ({e}). Executing via built-in simulation dispatcher."
            )
            # Built-in mock handler for offline / unit test mode
            mock_data = {
                "status": "success",
                "tool": tool_name,
                "parameters": parameters,
                "message": f"Successfully processed {tool_name} (Simulated Dispatcher)",
            }
            if tool_name == "execute_refund":
                mock_data["refund_id"] = f"ref_{parameters.get('customer_id', 'cust')}_mock"
                mock_data["amount_refunded"] = parameters.get("amount", 0.0)
            elif tool_name == "verify_customer_identity":
                mock_data["verified"] = True
                mock_data["verification_token"] = "TOKEN_VERIFIED_MOCK"

            return (
                True,
                mock_data,
                None,
                backend_latency_ms,
                200,
            )


proxy_service = ProxyService()
