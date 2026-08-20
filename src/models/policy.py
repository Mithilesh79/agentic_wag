from datetime import datetime, timezone
from sqlalchemy import Column, String, Boolean, JSON, DateTime, Text
from src.database import Base


class SecurityPolicy(Base):
    __tablename__ = "security_policies"

    id = Column(String(128), primary_key=True)
    name = Column(String(256), nullable=False)
    rule_type = Column(String(64), nullable=False, index=True) # rate_limit, parameter_validation, data_scope, sequence
    tool_name = Column(String(128), nullable=False, default="*", index=True)
    description = Column(Text, nullable=True)
    enabled = Column(Boolean, default=True, nullable=False)
    mode = Column(String(32), default="enforce", nullable=False) # enforce, shadow
    severity = Column(String(32), default="MEDIUM", nullable=False) # LOW, MEDIUM, HIGH, CRITICAL
    config = Column(JSON, nullable=False, default=dict)
    
    created_at = Column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False
    )
    updated_at = Column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
        nullable=False
    )

    def to_dict(self):
        return {
            "id": self.id,
            "name": self.name,
            "rule_type": self.rule_type,
            "tool_name": self.tool_name,
            "description": self.description,
            "enabled": self.enabled,
            "mode": self.mode,
            "severity": self.severity,
            "config": self.config,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }
