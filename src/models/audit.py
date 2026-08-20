import uuid
from datetime import datetime, timezone
from sqlalchemy import Column, String, DateTime, Float, JSON, Integer, Text
from src.database import Base


class AuditLog(Base):
    __tablename__ = "audit_logs"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    timestamp = Column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        index=True,
        nullable=False,
    )
    agent_id = Column(String(128), index=True, nullable=False)
    session_id = Column(String(128), index=True, nullable=False)
    tool_name = Column(String(128), index=True, nullable=False)
    
    # Parameters (Sanitized & Original for security review)
    parameters = Column(JSON, nullable=False, default=dict)
    sanitized_parameters = Column(JSON, nullable=False, default=dict)
    context = Column(JSON, nullable=True, default=dict)
    
    # Evaluation Outcome
    disposition = Column(String(32), index=True, nullable=False) # ALLOW, BLOCK, SHADOW_BLOCK
    passed = Column(String(10), nullable=False) # "true", "false"
    blocking_rule_id = Column(String(128), nullable=True)
    blocking_rule_name = Column(String(256), nullable=True)
    violation_reason = Column(Text, nullable=True)
    severity = Column(String(32), nullable=True)
    
    # Detailed breakdown of each rule checked
    rule_evaluations = Column(JSON, nullable=False, default=list)
    
    # Performance Telemetry
    waf_latency_ms = Column(Float, nullable=False, default=0.0)
    backend_latency_ms = Column(Float, nullable=True, default=0.0)
    http_status = Column(Integer, nullable=False, default=200)

    def to_dict(self):
        ts = self.timestamp
        if ts is not None:
            if ts.tzinfo is None:
                ts = ts.replace(tzinfo=timezone.utc)
            ts_str = ts.isoformat()
        else:
            ts_str = None
        return {
            "id": self.id,
            "timestamp": ts_str,
            "agent_id": self.agent_id,
            "session_id": self.session_id,
            "tool_name": self.tool_name,
            "parameters": self.parameters,
            "sanitized_parameters": self.sanitized_parameters,
            "context": self.context,
            "disposition": self.disposition,
            "passed": self.passed,
            "blocking_rule_id": self.blocking_rule_id,
            "blocking_rule_name": self.blocking_rule_name,
            "violation_reason": self.violation_reason,
            "severity": self.severity,
            "rule_evaluations": self.rule_evaluations,
            "waf_latency_ms": self.waf_latency_ms,
            "backend_latency_ms": self.backend_latency_ms,
            "http_status": self.http_status,
        }
