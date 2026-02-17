"""Review task model (for escalated refunds)."""

import uuid
from sqlalchemy import ForeignKey, String
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, TimestampMixin


class ReviewTask(Base, TimestampMixin):
    """Manual review task for escalated refunds."""

    __tablename__ = "review_tasks"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    refund_request_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("refund_requests.id", ondelete="CASCADE"),
        nullable=False,
        unique=True,
    )
    assigned_to: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    priority: Mapped[str] = mapped_column(
        String(20), nullable=False, default="normal"
    )
    status: Mapped[str] = mapped_column(
        String(50), nullable=False, default="open", index=True
    )

    refund_request: Mapped["RefundRequest"] = relationship(
        "RefundRequest", back_populates="review_task"
    )
