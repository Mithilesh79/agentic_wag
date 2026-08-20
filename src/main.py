import os
import uvicorn
import logging
from contextlib import asynccontextmanager
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse, JSONResponse

from config.settings import settings
from src.database import init_db, get_redis_client, AsyncSessionLocal
from src.services.policy_service import policy_service
from src.rules.engine import waf_engine
from src.api.v1 import api_v1_router

# Configure Structured Logging
logging.basicConfig(
    level=getattr(logging, settings.LOG_LEVEL.upper(), logging.INFO),
    format="%(asctime)s [%(levelname)s] [%(name)s] %(message)s",
)
logger = logging.getLogger("agent_waf.main")


@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info(f"Starting {settings.APP_NAME} v{settings.APP_VERSION} ({settings.ENVIRONMENT})...")
    # Initialize DB & Redis
    await init_db()
    await get_redis_client()

    # Load initial policies into database / runtime engine
    async with AsyncSessionLocal() as session:
        await policy_service.sync_policies_to_engine(session)

    logger.info("Agent WAF Gateway ready to govern tool invocations.")
    yield
    logger.info("Shutting down Agent WAF Gateway...")


app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    description="Enterprise Web Application Firewall for Autonomous AI Agents",
    lifespan=lifespan,
    docs_url="/docs",
    redoc_url="/redoc",
)

# CORS Policy
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Health & Metrics Probes
@app.get("/healthz", tags=["Observability"])
@app.get("/health", tags=["Observability"])
@app.get("/status", tags=["Observability"])
@app.get("/api/health", tags=["Observability"])
async def health_check():
    db_status = "connected"
    try:
        from sqlalchemy import text
        async with AsyncSessionLocal() as session:
            await session.execute(text("SELECT 1"))
    except Exception as e:
        db_status = f"error: {str(e)}"

    redis_status = "connected"
    try:
        r = await get_redis_client()
        await r.ping()
    except Exception as e:
        redis_status = f"error: {str(e)}"

    is_healthy = db_status == "connected" and redis_status == "connected"

    return JSONResponse(
        status_code=200 if is_healthy else 503,
        content={
            "status": "healthy" if is_healthy else "degraded",
            "app": settings.APP_NAME,
            "version": settings.APP_VERSION,
            "environment": settings.ENVIRONMENT,
            "global_waf_mode": waf_engine.global_mode,
            "active_rules_count": len(waf_engine.rules),
            "components": {
                "database": db_status,
                "redis": redis_status,
                "rule_engine": "operational",
            }
        }
    )


# Include API v1 Router
app.include_router(api_v1_router)

# Mount Frontend Static Directory
frontend_dir = os.path.join(os.path.dirname(os.path.dirname(__file__)), "frontend")
if os.path.exists(frontend_dir):
    app.mount("/static", StaticFiles(directory=frontend_dir), name="static")

    @app.get("/", tags=["Dashboard"])
    async def serve_dashboard():
        return FileResponse(os.path.join(frontend_dir, "index.html"))


if __name__ == "__main__":
    uvicorn.run(
        "src.main:app",
        host=settings.HOST,
        port=settings.PORT,
        reload=(settings.ENVIRONMENT == "development"),
        log_level=settings.LOG_LEVEL.lower(),
    )
