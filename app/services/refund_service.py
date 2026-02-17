"""Refund workflow: evaluate fraud, approve/reject/escalate, trigger refund."""

import uuid
from datetime import datetime, timedelta, timezone
from decimal import Decimal

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.chargeback import Chargeback
from app.models.fraud_evaluation import FraudEvaluation
from app.models.order import Order
from app.models.payment import Payment
from app.models.refund_request import RefundRequest
from app.models.review_task import ReviewTask
from app.models.user import User
from app.services.fraud_engine.rule_engine import RuleContext
from app.services.fraud_engine.risk_scorer import evaluate_refund_request
from app.services.payment_providers.base import PaymentProviderBase
from app.services.payment_providers.registry import get_provider


async def build_rule_context(
    session: AsyncSession,
    user_id: uuid.UUID,
    order_id: uuid.UUID,
    amount_cents: int,
    request_ip_country: str | None,
    shipping_country: str | None,
) -> RuleContext:
    """Build RuleContext from DB: user/order history, cards, chargebacks, etc."""
    # Refund count in last 90 days
    since = datetime.now(timezone.utc) - timedelta(days=90)
    refund_count_result = await session.execute(
        select(func.count(RefundRequest.id)).where(
            RefundRequest.user_id == user_id,
            RefundRequest.created_at >= since,
        )
    )
    user_refund_count_90d = refund_count_result.scalar() or 0

    # Order count and first order amount
    orders_result = await session.execute(
        select(Order).where(Order.user_id == user_id).order_by(Order.created_at.asc())
    )
    orders_list = list(orders_result.scalars().all())
    user_order_count = len(orders_list)
    user_first_order_amount_cents = (
        int(orders_list[0].total_amount_cents) if orders_list else None
    )

    # Distinct cards (by fingerprint)
    order_ids_subq = select(Order.id).where(Order.user_id == user_id)
    cards_result = await session.execute(
        select(func.count(func.distinct(Payment.card_fingerprint))).where(
            Payment.order_id.in_(order_ids_subq),
            Payment.card_fingerprint.isnot(None),
        )
    )
    distinct_cards_count = cards_result.scalar() or 0

    # Chargeback count
    cb_result = await session.execute(
        select(func.count(Chargeback.id)).where(Chargeback.user_id == user_id)
    )
    chargeback_count = cb_result.scalar() or 0

    # Geo: IP vs shipping
    ip_mismatch = bool(
        request_ip_country
        and shipping_country
        and request_ip_country.upper() != shipping_country.upper()
    )
    high_risk_countries = ["XX"]  # placeholder; load from config/DB
    high_risk_country = (
        request_ip_country is not None
        and request_ip_country.upper() in [c.upper() for c in high_risk_countries]
    )

    return RuleContext(
        user_id=str(user_id),
        order_id=str(order_id),
        amount_cents=amount_cents,
        currency="USD",
        user_refund_count_90d=user_refund_count_90d,
        user_order_count=user_order_count,
        user_first_order_amount_cents=user_first_order_amount_cents,
        distinct_cards_count=distinct_cards_count,
        request_ip_country=request_ip_country,
        shipping_country=shipping_country,
        ip_mismatch=ip_mismatch,
        is_vpn_or_proxy=False,  # would come from IP lookup service
        high_risk_country=high_risk_country,
        chargeback_count=chargeback_count,
    )


async def process_refund_request(
    session: AsyncSession,
    refund: RefundRequest,
    idempotency_key: str | None = None,
) -> tuple[RefundRequest, FraudEvaluation | None]:
    """
    Evaluate refund, create FraudEvaluation, update refund status,
    create review task if escalated, trigger payment refund if approved.
    Returns (refund_request, fraud_evaluation).
    """
    order = (await session.get(Order, refund.order_id)) or None
    if not order:
        raise ValueError("Order not found")
    context = await build_rule_context(
        session,
        user_id=refund.user_id,
        order_id=refund.order_id,
        amount_cents=refund.amount_cents,
        request_ip_country=str(order.ip_address).split("/")[0] if order.ip_address else None,
        shipping_country=order.shipping_country,
    )
    eval_result = await evaluate_refund_request(session, context, use_ml=True)

    # Persist evaluation
    evaluation = FraudEvaluation(
        refund_request_id=refund.id,
        final_score=eval_result.final_score,
        decision=eval_result.decision,
        decision_reason=eval_result.decision_reason,
        triggered_rules=eval_result.triggered_rules,
        rule_contributions=eval_result.rule_contributions,
        ml_score=float(eval_result.ml_score) if eval_result.ml_score is not None else None,
        ml_used=eval_result.ml_used,
        features_snapshot=eval_result.features_snapshot,
    )
    session.add(evaluation)
    await session.flush()

    refund.risk_score = eval_result.final_score
    refund.evaluation_id = evaluation.id
    refund.decision_reason = eval_result.decision_reason

    if eval_result.decision == "approve":
        refund.status = "approved"
        refund.decision = "auto_approve"
        # Trigger payment refund (async task in production)
        payment = (
            await session.execute(
                select(Payment).where(
                    Payment.order_id == refund.order_id,
                    Payment.status == "succeeded",
                ).limit(1)
            )
        )
        pay = payment.scalar_one_or_none()
        if pay:
            provider = get_provider(pay.provider)
            if provider:
                try:
                    await provider.refund(pay.provider_payment_id, refund.amount_cents)
                except Exception:
                    refund.status = "failed"
                    refund.decision_reason = "Payment refund failed"
    elif eval_result.decision == "reject":
        refund.status = "rejected"
        refund.decision = "auto_reject"
    else:
        refund.status = "escalated"
        refund.decision = "manual_review"
        task = ReviewTask(
            refund_request_id=refund.id,
            status="open",
            priority="high" if eval_result.final_score >= 50 else "normal",
        )
        session.add(task)

    await session.flush()
    return refund, evaluation
