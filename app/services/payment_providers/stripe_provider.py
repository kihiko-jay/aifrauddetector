"""Stripe payment provider (refunds)."""

from typing import Optional

from app.config import get_settings
from app.services.payment_providers.base import PaymentProviderBase

settings = get_settings()


class StripeProvider(PaymentProviderBase):
    """Stripe API for refunds."""

    def __init__(self) -> None:
        self._client = None

    def _get_client(self):
        if self._client is None and settings.stripe_api_key:
            import stripe
            stripe.api_key = settings.stripe_api_key
            self._client = stripe
        return self._client

    async def refund(
        self, provider_payment_id: str, amount_cents: int
    ) -> Optional[str]:
        """Create Stripe refund. Returns refund id or None."""
        stripe = self._get_client()
        if not stripe:
            return None
        try:
            # Stripe refunds in cents for USD
            refund = stripe.Refund.create(
                payment_intent=provider_payment_id,
                amount=amount_cents,
            )
            return refund.id
        except Exception:
            return None

    async def get_payment(self, provider_payment_id: str) -> Optional[dict]:
        """Fetch payment intent from Stripe."""
        stripe = self._get_client()
        if not stripe:
            return None
        try:
            pi = stripe.PaymentIntent.retrieve(provider_payment_id)
            return {
                "id": pi.id,
                "amount": pi.amount,
                "status": pi.status,
                "currency": pi.currency,
            }
        except Exception:
            return None
