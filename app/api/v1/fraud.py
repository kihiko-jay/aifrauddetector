"""Fraud rules admin endpoints."""

import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_admin
from app.db.session import get_async_session
from app.models.fraud_rule import FraudRule
from app.models.user import User
from app.schemas.fraud import FraudRuleResponse, FraudRuleUpdate

router = APIRouter()


@router.get("/rules", response_model=list[FraudRuleResponse])
async def list_fraud_rules(
    session: Annotated[AsyncSession, Depends(get_async_session)],
    user: Annotated[User, Depends(get_current_admin)],
) -> list[FraudRuleResponse]:
    """Admin: list all fraud rules (configurable from DB)."""
    result = await session.execute(
        select(FraudRule).order_by(FraudRule.sort_order, FraudRule.rule_key)
    )
    rules = result.scalars().all()
    return [
        FraudRuleResponse(
            id=r.id,
            rule_key=r.rule_key,
            name=r.name,
            description=r.description,
            rule_type=r.rule_type,
            config=r.config or {},
            weight=float(r.weight),
            is_enabled=r.is_enabled,
            sort_order=r.sort_order,
            created_at=r.created_at,
        )
        for r in rules
    ]


@router.put("/rules/{rule_id}", response_model=FraudRuleResponse)
async def update_fraud_rule(
    rule_id: uuid.UUID,
    payload: FraudRuleUpdate,
    session: Annotated[AsyncSession, Depends(get_async_session)],
    user: Annotated[User, Depends(get_current_admin)],
) -> FraudRuleResponse:
    """Admin: update a fraud rule (name, config, weight, is_enabled, sort_order)."""
    result = await session.execute(select(FraudRule).where(FraudRule.id == rule_id))
    rule = result.scalar_one_or_none()
    if not rule:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Rule not found")
    if payload.name is not None:
        rule.name = payload.name
    if payload.description is not None:
        rule.description = payload.description
    if payload.config is not None:
        rule.config = payload.config
    if payload.weight is not None:
        rule.weight = payload.weight
    if payload.is_enabled is not None:
        rule.is_enabled = payload.is_enabled
    if payload.sort_order is not None:
        rule.sort_order = payload.sort_order
    await session.flush()
    await session.refresh(rule)
    return FraudRuleResponse(
        id=rule.id,
        rule_key=rule.rule_key,
        name=rule.name,
        description=rule.description,
        rule_type=rule.rule_type,
        config=rule.config or {},
        weight=float(rule.weight),
        is_enabled=rule.is_enabled,
        sort_order=rule.sort_order,
        created_at=rule.created_at,
    )
