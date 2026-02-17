"""Refund request/response schemas."""

from datetime import datetime
from typing import Any
from uuid import UUID

from pydantic import BaseModel, Field


class RefundCreate(BaseModel):
    order_id: UUID
    amount_cents: int = Field(..., ge=0)
    currency: str = "USD"
    reason: str | None = None
    reason_detail: str | None = None
    idempotency_key: str | None = None


class RefundResponse(BaseModel):
    id: UUID
    order_id: UUID
    user_id: UUID
    amount_cents: int
    currency: str
    status: str
    decision: str | None
    decision_reason: str | None
    risk_score: int | None
    evaluation_id: UUID | None
    created_at: datetime

    class Config:
        from_attributes = True


class RefundDetailResponse(RefundResponse):
    evaluation: "FraudEvaluationResponse | None" = None


class FraudEvaluationResponse(BaseModel):
    id: UUID
    final_score: int
    decision: str
    decision_reason: str | None
    triggered_rules: list[dict[str, Any]] = []
    rule_contributions: list[dict[str, Any]] = []
    ml_score: float | None
    ml_used: bool
    features_snapshot: dict[str, Any] | None
    created_at: datetime

    class Config:
        from_attributes = True


RefundDetailResponse.model_rebuild()
