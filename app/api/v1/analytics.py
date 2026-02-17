"""Analytics endpoints: risk distribution, etc."""

from typing import Annotated

from fastapi import APIRouter, Depends, Query
from sqlalchemy import case, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_admin
from app.db.session import get_async_session
from app.models.fraud_evaluation import FraudEvaluation
from app.models.user import User
from app.schemas.fraud import (
    RiskDistributionBucket,
    RiskDistributionResponse,
)

router = APIRouter()


@router.get("/risk-distribution", response_model=RiskDistributionResponse)
async def get_risk_distribution(
    session: Annotated[AsyncSession, Depends(get_async_session)],
    user: Annotated[User, Depends(get_current_admin)],
    days: int = Query(30, ge=1, le=365),
) -> RiskDistributionResponse:
    """Admin: risk score distribution (0-30, 31-70, 71-100) over last N days."""
    from datetime import datetime, timedelta, timezone
    since = datetime.now(timezone.utc) - timedelta(days=days)
    bucket_expr = case(
        (FraudEvaluation.final_score <= 30, "0-30"),
        (FraudEvaluation.final_score <= 70, "31-70"),
        (FraudEvaluation.final_score <= 100, "71-100"),
        else_="other",
    )
    q = (
        select(bucket_expr.label("bucket"), func.count(FraudEvaluation.id).label("count"))
        .where(FraudEvaluation.created_at >= since)
        .group_by(bucket_expr)
    )
    result = await session.execute(q)
    rows = result.all()
    total = sum(r.count for r in rows)
    buckets = [
        RiskDistributionBucket(
            bucket=r.bucket,
            count=r.count,
            percentage=round(100.0 * r.count / total, 2) if total else 0,
        )
        for r in rows
    ]
    return RiskDistributionResponse(buckets=buckets, total=total)
