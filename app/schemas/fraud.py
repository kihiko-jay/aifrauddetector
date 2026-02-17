"""Fraud rules and analytics schemas."""

from datetime import datetime
from typing import Any
from uuid import UUID

from pydantic import BaseModel, Field


class FraudRuleResponse(BaseModel):
    id: UUID
    rule_key: str
    name: str
    description: str | None
    rule_type: str
    config: dict[str, Any]
    weight: float
    is_enabled: bool
    sort_order: int
    created_at: datetime

    class Config:
        from_attributes = True


class FraudRuleUpdate(BaseModel):
    name: str | None = None
    description: str | None = None
    config: dict[str, Any] | None = None
    weight: float | None = None
    is_enabled: bool | None = None
    sort_order: int | None = None


class RiskDistributionBucket(BaseModel):
    bucket: str  # e.g. "0-30", "31-70", "71-100"
    count: int
    percentage: float


class RiskDistributionResponse(BaseModel):
    buckets: list[RiskDistributionBucket]
    total: int


class UserRiskProfileResponse(BaseModel):
    user_id: UUID
    refund_count_90d: int
    order_count: int
    chargeback_count: int
    distinct_cards: int
    last_refund_at: datetime | None
    risk_summary: str
