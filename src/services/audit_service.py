import json
import logging
from typing import Any, Dict, List, Optional, Set
from datetime import datetime, timezone
from sqlalchemy import select, func, desc
from sqlalchemy.ext.asyncio import AsyncSession
from fastapi import WebSocket

from src.models.audit import AuditLog
from src.schemas.proxy import Disposition, RuleEvaluationDetail
from src.schemas.telemetry import TelemetryEvent, MetricStats

logger = logging.getLogger("agent_waf.services.audit")


class AuditService:
    def __init__(self):
        self.active_websockets: Set[WebSocket] = set()

    async def register_websocket(self, websocket: WebSocket):
        await websocket.accept()
        self.active_websockets.add(websocket)
        logger.info(f"WebSocket client connected. Total clients: {len(self.active_websockets)}")

    def unregister_websocket(self, websocket: WebSocket):
        if websocket in self.active_websockets:
            self.active_websockets.remove(websocket)
            logger.info(f"WebSocket client disconnected. Total clients: {len(self.active_websockets)}")

    async def broadcast_event(self, event_data: Dict[str, Any]):
        if not self.active_websockets:
            return

        dead_sockets = set()
        message_json = json.dumps(event_data)
        for ws in self.active_websockets:
            try:
                await ws.send_text(message_json)
            except Exception:
                dead_sockets.add(ws)

        for ws in dead_sockets:
            self.unregister_websocket(ws)

    async def record_audit_log(
        self,
        db: AsyncSession,
        agent_id: str,
        session_id: str,
        tool_name: str,
        parameters: Dict[str, Any],
        sanitized_parameters: Dict[str, Any],
        context: Dict[str, Any],
        disposition: Disposition,
        passed: bool,
        blocking_rule_id: Optional[str],
        blocking_rule_name: Optional[str],
        violation_reason: Optional[str],
        severity: Optional[str],
        rule_evaluations: List[RuleEvaluationDetail],
        waf_latency_ms: float,
        backend_latency_ms: Optional[float] = 0.0,
        http_status: int = 200,
    ) -> AuditLog:
        audit_entry = AuditLog(
            agent_id=agent_id,
            session_id=session_id,
            tool_name=tool_name,
            parameters=parameters,
            sanitized_parameters=sanitized_parameters,
            context=context,
            disposition=disposition.value,
            passed=str(passed).lower(),
            blocking_rule_id=blocking_rule_id,
            blocking_rule_name=blocking_rule_name,
            violation_reason=violation_reason,
            severity=severity,
            rule_evaluations=[d.model_dump() for d in rule_evaluations],
            waf_latency_ms=waf_latency_ms,
            backend_latency_ms=backend_latency_ms,
            http_status=http_status,
        )

        db.add(audit_entry)
        await db.commit()
        await db.refresh(audit_entry)

        # Broadcast live telemetry over WebSocket
        summary_str = ", ".join(f"{k}={v}" for k, v in sanitized_parameters.items())
        if len(summary_str) > 80:
            summary_str = summary_str[:77] + "..."

        ts = audit_entry.timestamp
        if ts is not None:
            if ts.tzinfo is None:
                ts = ts.replace(tzinfo=timezone.utc)
            ts_str = ts.isoformat()
        else:
            ts_str = datetime.now(timezone.utc).isoformat()

        telemetry_event = TelemetryEvent(
            event_type="AUDIT_EVENT",
            audit_id=audit_entry.id,
            timestamp=ts_str,
            agent_id=agent_id,
            session_id=session_id,
            tool_name=tool_name,
            disposition=disposition.value,
            passed=passed,
            blocking_rule=blocking_rule_name,
            violation_reason=violation_reason,
            severity=severity,
            waf_latency_ms=waf_latency_ms,
            parameters_summary=summary_str or "{}",
        )

        await self.broadcast_event(telemetry_event.model_dump())
        return audit_entry

    async def get_metrics(self, db: AsyncSession) -> MetricStats:
        try:
            # Query counts
            total_q = await db.execute(select(func.count(AuditLog.id)))
            total = total_q.scalar() or 0

            allow_q = await db.execute(
                select(func.count(AuditLog.id)).where(AuditLog.disposition == "ALLOW")
            )
            allowed = allow_q.scalar() or 0

            block_q = await db.execute(
                select(func.count(AuditLog.id)).where(AuditLog.disposition == "BLOCK")
            )
            blocked = block_q.scalar() or 0

            shadow_q = await db.execute(
                select(func.count(AuditLog.id)).where(AuditLog.disposition == "SHADOW_BLOCK")
            )
            shadow = shadow_q.scalar() or 0

            # Avg Latency
            latency_q = await db.execute(select(func.avg(AuditLog.waf_latency_ms)))
            avg_latency = latency_q.scalar() or 0.0

            # Block rate
            block_rate = round((blocked / total * 100), 2) if total > 0 else 0.0

            # Top threat rules
            threats_q = await db.execute(
                select(
                    AuditLog.blocking_rule_name,
                    func.count(AuditLog.id).label("count")
                )
                .where(AuditLog.blocking_rule_name.isnot(None))
                .group_by(AuditLog.blocking_rule_name)
                .order_by(desc("count"))
                .limit(5)
            )
            top_threats = [
                {"rule_name": r[0], "count": r[1]} for r in threats_q.all()
            ]

            return MetricStats(
                total_invocations=total,
                allowed_count=allowed,
                blocked_count=blocked,
                shadow_count=shadow,
                block_rate_percentage=block_rate,
                avg_waf_latency_ms=round(avg_latency, 2),
                top_threat_rules=top_threats,
            )
        except Exception as e:
            logger.error(f"Error computing metrics: {e}")
            return MetricStats()


audit_service = AuditService()
