import logging
from fastapi import APIRouter, WebSocket, WebSocketDisconnect
from src.services.audit_service import audit_service

logger = logging.getLogger("agent_waf.api.websocket")

router = APIRouter(tags=["WebSocket Telemetry"])


@router.websocket("/v1/ws/telemetry")
async def websocket_telemetry_endpoint(websocket: WebSocket):
    """
    WebSocket endpoint for real-time security telemetry streaming to the SOC dashboard.
    """
    await audit_service.register_websocket(websocket)
    try:
        while True:
            # Keep socket alive and handle incoming client commands if any
            data = await websocket.receive_text()
            logger.debug(f"Received WS ping/message: {data}")
    except WebSocketDisconnect:
        audit_service.unregister_websocket(websocket)
    except Exception as e:
        logger.error(f"WebSocket error: {e}")
        audit_service.unregister_websocket(websocket)
