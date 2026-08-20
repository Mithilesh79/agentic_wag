from fastapi import APIRouter
from .proxy import router as proxy_router
from .policies import router as policies_router
from .audit import router as audit_router
from .websocket import router as ws_router
from .simulator import router as simulator_router

api_v1_router = APIRouter()
api_v1_router.include_router(proxy_router)
api_v1_router.include_router(policies_router)
api_v1_router.include_router(audit_router)
api_v1_router.include_router(ws_router)
api_v1_router.include_router(simulator_router)

__all__ = ["api_v1_router"]
