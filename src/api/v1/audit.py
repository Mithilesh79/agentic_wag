from typing import List, Optional
from fastapi import APIRouter, Depends, Query
from sqlalchemy import select, desc
from sqlalchemy.ext.asyncio import AsyncSession

from src.database import get_db_session
from src.models.audit import AuditLog
from src.schemas.telemetry import MetricStats
from src.services.audit_service import audit_service

router = APIRouter(prefix="/v1/audit", tags=["Audit & Telemetry"])


@router.get("/logs")
async def get_audit_logs(
    limit: int = Query(50, ge=1, le=500),
    offset: int = Query(0, ge=0),
    disposition: Optional[str] = Query(None, description="ALLOW, BLOCK, SHADOW_BLOCK"),
    agent_id: Optional[str] = Query(None),
    tool_name: Optional[str] = Query(None),
    db: AsyncSession = Depends(get_db_session),
):
    """
    Fetches filtered and paginated immutable audit logs.
    """
    stmt = select(AuditLog).order_by(desc(AuditLog.timestamp))

    if disposition:
        stmt = stmt.where(AuditLog.disposition == disposition.upper())
    if agent_id:
        stmt = stmt.where(AuditLog.agent_id == agent_id)
    if tool_name:
        stmt = stmt.where(AuditLog.tool_name == tool_name)

    stmt = stmt.limit(limit).offset(offset)
    result = await db.execute(stmt)
    logs = result.scalars().all()

    return {
        "total": len(logs),
        "limit": limit,
        "offset": offset,
        "logs": [log.to_dict() for log in logs],
    }


@router.get("/metrics", response_model=MetricStats)
async def get_metrics(db: AsyncSession = Depends(get_db_session)):
    """
    Calculates aggregated real-time security metrics.
    """
    return await audit_service.get_metrics(db)
