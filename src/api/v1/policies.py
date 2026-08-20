from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession

from src.database import get_db_session
from src.schemas.policy import (
    SecurityPolicyCreate,
    SecurityPolicyUpdate,
    SecurityPolicyResponse,
)
from src.services.policy_service import policy_service
from src.rules.engine import waf_engine

router = APIRouter(prefix="/v1/policies", tags=["Security Policies"])


class GlobalModeUpdate(BaseModel):
    mode: str # "enforce", "shadow", "disabled"


@router.get("", response_model=List[SecurityPolicyResponse])
async def list_policies(db: AsyncSession = Depends(get_db_session)):
    """
    Retrieves all active security policies.
    """
    policies = await policy_service.get_all_policies(db)
    if not policies:
        # If DB not yet populated, return from active in-memory / YAML rules
        return [
            SecurityPolicyResponse(
                id=r.rule_id,
                name=r.rule_name,
                rule_type=r.rule_type,
                tool_name=r.tool_name,
                enabled=r.enabled,
                mode=r.mode,
                severity=r.severity,
                config=r.config,
            )
            for r in waf_engine.rules
        ]
    return [
        SecurityPolicyResponse(
            id=p.id,
            name=p.name,
            rule_type=p.rule_type,
            tool_name=p.tool_name,
            description=p.description,
            enabled=p.enabled,
            mode=p.mode,
            severity=p.severity,
            config=p.config,
            created_at=p.created_at.isoformat() if p.created_at else None,
            updated_at=p.updated_at.isoformat() if p.updated_at else None,
        )
        for p in policies
    ]


@router.post("", response_model=SecurityPolicyResponse, status_code=status.HTTP_201_CREATED)
async def create_policy(
    policy_in: SecurityPolicyCreate,
    db: AsyncSession = Depends(get_db_session),
):
    """
    Creates a new security rule and hot-reloads the WAF engine.
    """
    existing = await policy_service.get_policy_by_id(db, policy_in.id)
    if existing:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Policy with ID '{policy_in.id}' already exists",
        )
    created = await policy_service.create_policy(db, policy_in)
    return SecurityPolicyResponse(
        id=created.id,
        name=created.name,
        rule_type=created.rule_type,
        tool_name=created.tool_name,
        description=created.description,
        enabled=created.enabled,
        mode=created.mode,
        severity=created.severity,
        config=created.config,
        created_at=created.created_at.isoformat() if created.created_at else None,
        updated_at=created.updated_at.isoformat() if created.updated_at else None,
    )


@router.patch("/{policy_id}", response_model=SecurityPolicyResponse)
async def update_policy(
    policy_id: str,
    updates: SecurityPolicyUpdate,
    db: AsyncSession = Depends(get_db_session),
):
    """
    Updates rule properties (e.g. toggle enforce vs shadow mode or enabled/disabled).
    """
    updated = await policy_service.update_policy(db, policy_id, updates)
    if not updated:
        # Check in memory rules if DB was empty
        for r in waf_engine.rules:
            if r.rule_id == policy_id:
                if updates.mode is not None:
                    r.mode = updates.mode
                if updates.enabled is not None:
                    r.enabled = updates.enabled
                return SecurityPolicyResponse(
                    id=r.rule_id,
                    name=r.rule_name,
                    rule_type=r.rule_type,
                    tool_name=r.tool_name,
                    enabled=r.enabled,
                    mode=r.mode,
                    severity=r.severity,
                    config=r.config,
                )
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Policy with ID '{policy_id}' not found",
        )

    return SecurityPolicyResponse(
        id=updated.id,
        name=updated.name,
        rule_type=updated.rule_type,
        tool_name=updated.tool_name,
        description=updated.description,
        enabled=updated.enabled,
        mode=updated.mode,
        severity=updated.severity,
        config=updated.config,
        created_at=updated.created_at.isoformat() if updated.created_at else None,
        updated_at=updated.updated_at.isoformat() if updated.updated_at else None,
    )


@router.post("/global-mode")
async def set_global_mode(mode_in: GlobalModeUpdate):
    """
    Sets global WAF enforcement mode ('enforce', 'shadow', or 'disabled').
    """
    valid_modes = {"enforce", "shadow", "disabled"}
    if mode_in.mode not in valid_modes:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Invalid mode. Must be one of: {list(valid_modes)}",
        )
    waf_engine.global_mode = mode_in.mode
    return {"status": "success", "global_mode": waf_engine.global_mode}


@router.get("/global-mode")
async def get_global_mode():
    return {"global_mode": waf_engine.global_mode}
