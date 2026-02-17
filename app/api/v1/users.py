"""User endpoints: list, create (admin), risk profile."""

import uuid
from datetime import datetime, timedelta, timezone
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_admin
from app.core.security import get_password_hash
from app.db.session import get_async_session
from app.models.chargeback import Chargeback
from app.models.order import Order
from app.models.payment import Payment
from app.models.refund_request import RefundRequest
from app.models.user import User
from app.schemas.auth import UserCreate, UserResponse
from app.schemas.fraud import UserRiskProfileResponse

router = APIRouter()


@router.get("", response_model=list[UserResponse])
async def list_users(
    session: Annotated[AsyncSession, Depends(get_async_session)],
    user: Annotated[User, Depends(get_current_admin)],
) -> list[UserResponse]:
    """Admin: list all users (email, role, is_active)."""
    result = await session.execute(
        select(User).order_by(User.created_at.desc())
    )
    users = result.scalars().all()
    return [
        UserResponse(
            id=str(u.id),
            email=u.email,
            full_name=u.full_name,
            role=u.role,
            is_active=u.is_active,
        )
        for u in users
    ]


@router.post("", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
async def create_user(
    payload: UserCreate,
    session: Annotated[AsyncSession, Depends(get_async_session)],
    user: Annotated[User, Depends(get_current_admin)],
) -> UserResponse:
    """Admin: create a new user (email, password, full_name, role)."""
    existing = await session.execute(
        select(User).where(User.email == payload.email)
    )
    if existing.scalar_one_or_none() is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Email already registered",
        )
    new_user = User(
        id=uuid.uuid4(),
        email=payload.email,
        password_hash=get_password_hash(payload.password),
        full_name=payload.full_name,
        role=payload.role,
        is_active=True,
    )
    session.add(new_user)
    await session.commit()
    await session.refresh(new_user)
    return UserResponse(
        id=str(new_user.id),
        email=new_user.email,
        full_name=new_user.full_name,
        role=new_user.role,
        is_active=new_user.is_active,
    )


@router.get("/{user_id}/risk-profile", response_model=UserRiskProfileResponse)
async def get_user_risk_profile(
    user_id: uuid.UUID,
    session: Annotated[AsyncSession, Depends(get_async_session)],
    user: Annotated[User, Depends(get_current_admin)],
) -> UserRiskProfileResponse:
    """Admin: get risk profile for a user (refunds, orders, chargebacks, cards)."""
    since_90 = datetime.now(timezone.utc) - timedelta(days=90)
    refund_count = await session.execute(
        select(func.count(RefundRequest.id)).where(
            RefundRequest.user_id == user_id,
            RefundRequest.created_at >= since_90,
        )
    )
    order_count = await session.execute(
        select(func.count(Order.id)).where(Order.user_id == user_id)
    )
    chargeback_count = await session.execute(
        select(func.count(Chargeback.id)).where(Chargeback.user_id == user_id)
    )
    order_ids = select(Order.id).where(Order.user_id == user_id)
    distinct_cards = await session.execute(
        select(func.count(func.distinct(Payment.card_fingerprint))).where(
            Payment.order_id.in_(order_ids),
            Payment.card_fingerprint.isnot(None),
        )
    )
    last_refund = await session.execute(
        select(func.max(RefundRequest.created_at)).where(
            RefundRequest.user_id == user_id
        )
    )
    refund_count_val = refund_count.scalar() or 0
    chargeback_count_val = chargeback_count.scalar() or 0
    if refund_count_val > 3 or chargeback_count_val > 0:
        risk_summary = "Elevated risk"
    elif refund_count_val > 1:
        risk_summary = "Moderate risk"
    else:
        risk_summary = "Low risk"
    return UserRiskProfileResponse(
        user_id=user_id,
        refund_count_90d=refund_count_val,
        order_count=order_count.scalar() or 0,
        chargeback_count=chargeback_count_val,
        distinct_cards=distinct_cards.scalar() or 0,
        last_refund_at=last_refund.scalar(),
        risk_summary=risk_summary,
    )
