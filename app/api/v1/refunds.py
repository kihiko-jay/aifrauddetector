"""Refund endpoints: list, get, create."""

import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_admin, get_current_user
from app.core.rate_limit import rate_limit_dependency
from app.db.session import get_async_session
from app.models.order import Order
from app.models.refund_request import RefundRequest
from app.models.user import User
from app.schemas.refund import (
    FraudEvaluationResponse,
    RefundCreate,
    RefundDetailResponse,
    RefundResponse,
)
from app.services.audit_service import log_audit
from app.services.refund_service import process_refund_request

router = APIRouter(dependencies=[Depends(rate_limit_dependency)])


@router.get("", response_model=list[RefundResponse])
async def list_refunds(
    session: Annotated[AsyncSession, Depends(get_async_session)],
    user: Annotated[User, Depends(get_current_admin)],
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=100),
    status_filter: str | None = Query(None, alias="status"),
) -> list[RefundResponse]:
    """Admin: list all refund requests with optional status filter."""
    q = select(RefundRequest).order_by(RefundRequest.created_at.desc())
    if status_filter:
        q = q.where(RefundRequest.status == status_filter)
    q = q.offset(skip).limit(limit)
    result = await session.execute(q)
    refunds_list = result.scalars().all()
    return [
        RefundResponse(
            id=r.id,
            order_id=r.order_id,
            user_id=r.user_id,
            amount_cents=r.amount_cents,
            currency=r.currency,
            status=r.status,
            decision=r.decision,
            decision_reason=r.decision_reason,
            risk_score=r.risk_score,
            evaluation_id=r.evaluation_id,
            created_at=r.created_at,
        )
        for r in refunds_list
    ]


@router.get("/{refund_id}", response_model=RefundDetailResponse)
async def get_refund(
    refund_id: uuid.UUID,
    session: Annotated[AsyncSession, Depends(get_async_session)],
    user: Annotated[User, Depends(get_current_admin)],
) -> RefundDetailResponse:
    """Admin: get refund by id with evaluation details."""
    result = await session.execute(
        select(RefundRequest).where(RefundRequest.id == refund_id)
    )
    refund = result.scalar_one_or_none()
    if not refund:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Refund not found")
    eval_resp = None
    if refund.evaluation_id and refund.evaluation:
        ev = refund.evaluation
        eval_resp = FraudEvaluationResponse(
            id=ev.id,
            final_score=ev.final_score,
            decision=ev.decision,
            decision_reason=ev.decision_reason,
            triggered_rules=ev.triggered_rules or [],
            rule_contributions=ev.rule_contributions or [],
            ml_score=float(ev.ml_score) if ev.ml_score is not None else None,
            ml_used=ev.ml_used,
            features_snapshot=ev.features_snapshot,
            created_at=ev.created_at,
        )
    return RefundDetailResponse(
        id=refund.id,
        order_id=refund.order_id,
        user_id=refund.user_id,
        amount_cents=refund.amount_cents,
        currency=refund.currency,
        status=refund.status,
        decision=refund.decision,
        decision_reason=refund.decision_reason,
        risk_score=refund.risk_score,
        evaluation_id=refund.evaluation_id,
        created_at=refund.created_at,
        evaluation=eval_resp,
    )


@router.post("", response_model=RefundResponse, status_code=status.HTTP_201_CREATED)
async def create_refund(
    payload: RefundCreate,
    request: Request,
    session: Annotated[AsyncSession, Depends(get_async_session)],
    user: Annotated[User, Depends(get_current_user)],
) -> RefundResponse:
    """Submit a refund request. Evaluated by fraud engine; approve/reject/escalate."""
    # Idempotency: if key provided and exists, return existing
    if payload.idempotency_key:
        existing = await session.execute(
            select(RefundRequest).where(
                RefundRequest.idempotency_key == payload.idempotency_key
            )
        )
        existing_refund = existing.scalar_one_or_none()
        if existing_refund:
            return RefundResponse(
                id=existing_refund.id,
                order_id=existing_refund.order_id,
                user_id=existing_refund.user_id,
                amount_cents=existing_refund.amount_cents,
                currency=existing_refund.currency,
                status=existing_refund.status,
                decision=existing_refund.decision,
                decision_reason=existing_refund.decision_reason,
                risk_score=existing_refund.risk_score,
                evaluation_id=existing_refund.evaluation_id,
                created_at=existing_refund.created_at,
            )

    # Verify order belongs to user
    order_result = await session.execute(
        select(Order).where(
            Order.id == payload.order_id,
            Order.user_id == user.id,
        )
    )
    order = order_result.scalar_one_or_none()
    if not order:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Order not found or access denied",
        )
    if payload.amount_cents > order.total_amount_cents:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Refund amount exceeds order total",
        )

    refund = RefundRequest(
        idempotency_key=payload.idempotency_key,
        order_id=payload.order_id,
        user_id=user.id,
        amount_cents=payload.amount_cents,
        currency=payload.currency,
        reason=payload.reason,
        reason_detail=payload.reason_detail,
        status="pending",
    )
    session.add(refund)
    await session.flush()

    refund, _ = await process_refund_request(
        session, refund, idempotency_key=payload.idempotency_key
    )

    await log_audit(
        session,
        action="refund_request_created",
        user_id=user.id,
        resource_type="refund_request",
        resource_id=str(refund.id),
        details={"status": refund.status, "risk_score": refund.risk_score},
        ip_address=request.client.host if request.client else None,
        user_agent=request.headers.get("user-agent"),
    )

    return RefundResponse(
        id=refund.id,
        order_id=refund.order_id,
        user_id=refund.user_id,
        amount_cents=refund.amount_cents,
        currency=refund.currency,
        status=refund.status,
        decision=refund.decision,
        decision_reason=refund.decision_reason,
        risk_score=refund.risk_score,
        evaluation_id=refund.evaluation_id,
        created_at=refund.created_at,
    )
