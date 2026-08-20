import logging
from typing import Any, Dict, List, Optional
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from src.models.policy import SecurityPolicy
from src.schemas.policy import SecurityPolicyCreate, SecurityPolicyUpdate
from src.rules.engine import waf_engine

logger = logging.getLogger("agent_waf.services.policy")


class PolicyService:
    async def get_all_policies(self, db: AsyncSession) -> List[SecurityPolicy]:
        result = await db.execute(select(SecurityPolicy).order_by(SecurityPolicy.created_at))
        policies = result.scalars().all()
        return list(policies)

    async def get_policy_by_id(self, db: AsyncSession, policy_id: str) -> Optional[SecurityPolicy]:
        result = await db.execute(
            select(SecurityPolicy).where(SecurityPolicy.id == policy_id)
        )
        return result.scalar_one_or_none()

    async def create_policy(
        self, db: AsyncSession, policy_data: SecurityPolicyCreate
    ) -> SecurityPolicy:
        policy = SecurityPolicy(
            id=policy_data.id,
            name=policy_data.name,
            rule_type=policy_data.rule_type,
            tool_name=policy_data.tool_name,
            description=policy_data.description,
            enabled=policy_data.enabled,
            mode=policy_data.mode,
            severity=policy_data.severity,
            config=policy_data.config,
        )
        db.add(policy)
        await db.commit()
        await db.refresh(policy)

        # Sync runtime engine
        await self.sync_policies_to_engine(db)
        return policy

    async def update_policy(
        self, db: AsyncSession, policy_id: str, updates: SecurityPolicyUpdate
    ) -> Optional[SecurityPolicy]:
        policy = await self.get_policy_by_id(db, policy_id)
        if not policy:
            return None

        update_dict = updates.model_dump(exclude_unset=True)
        for key, val in update_dict.items():
            setattr(policy, key, val)

        await db.commit()
        await db.refresh(policy)

        # Sync runtime engine
        await self.sync_policies_to_engine(db)
        return policy

    async def delete_policy(self, db: AsyncSession, policy_id: str) -> bool:
        policy = await self.get_policy_by_id(db, policy_id)
        if not policy:
            return False

        await db.delete(policy)
        await db.commit()

        # Sync runtime engine
        await self.sync_policies_to_engine(db)
        return True

    async def sync_policies_to_engine(self, db: AsyncSession):
        """
        Reloads active policies from DB into WAFEngine memory.
        """
        policies = await self.get_all_policies(db)
        if policies:
            policy_dicts = [p.to_dict() for p in policies]
            waf_engine.load_rules_from_db_list(policy_dicts)
        else:
            # Fall back to YAML if DB is empty
            waf_engine.load_rules_from_yaml()


policy_service = PolicyService()
