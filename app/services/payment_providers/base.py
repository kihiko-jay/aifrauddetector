"""Base interface for payment providers."""

from abc import ABC, abstractmethod


class PaymentProviderBase(ABC):
    """Abstract base for Stripe, PayPal, etc."""

    @abstractmethod
    async def refund(self, provider_payment_id: str, amount_cents: int) -> str | None:
        """Create refund. Returns provider refund id or None."""
        ...

    @abstractmethod
    async def get_payment(self, provider_payment_id: str) -> dict | None:
        """Fetch payment details from provider."""
        ...
