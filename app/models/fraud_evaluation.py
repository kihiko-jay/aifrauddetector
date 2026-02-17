"""Fraud evaluation (decision trace) model."""

import uuid
from datetime import datetime
from sqlalchemy import Boolean, DateTime, ForeignKey, Integer, Numeric, String, Text, func
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base


class FraudEvaluation(Base):
    """Stored fraud evaluation with full explainability."""

    __tablename__ = "fraud_evaluations"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    refund_request_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("refund_requests.id", ondelete="CASCADE"),
        nullable=False,
    )
    final_score: Mapped[int] = mapped_column(Integer, nullable=False)
    decision: Mapped[str] = mapped_column(String(50), nullable=False)
    decision_reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    triggered_rules: Mapped[list] = mapped_column(JSONB, nullable=False, default=list)
    rule_contributions: Mapped[list] = mapped_column(
        JSONB, nullable=False, default=list
    )
    ml_score: Mapped[float | None] = mapped_column(Numeric(5, 4), nullable=True)
    ml_used: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    features_snapshot: Mapped[dict | None] = mapped_column(JSONB, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )

    refund_request: Mapped["RefundRequest"] = relationship(
        "RefundRequest",
        back_populates="evaluation",
        foreign_keys=[refund_request_id],
    )
