from datetime import datetime, timezone
from sqlalchemy import Column, String, JSON, DateTime
from src.database import Base


class AgentSessionState(Base):
    __tablename__ = "agent_sessions"

    session_id = Column(String(128), primary_key=True)
    agent_id = Column(String(128), nullable=False, index=True)
    tenant_id = Column(String(128), nullable=True)
    context = Column(JSON, nullable=False, default=dict)
    executed_tools = Column(JSON, nullable=False, default=list) # List of executed tool names in order
    created_at = Column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False
    )
    last_active = Column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
        nullable=False
    )

    def to_dict(self):
        return {
            "session_id": self.session_id,
            "agent_id": self.agent_id,
            "tenant_id": self.tenant_id,
            "context": self.context,
            "executed_tools": self.executed_tools,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "last_active": self.last_active.isoformat() if self.last_active else None,
        }
