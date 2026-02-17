"""Registry of payment providers by name."""

from typing import Dict, Type

from app.services.payment_providers.base import PaymentProviderBase
from app.services.payment_providers.stripe_provider import StripeProvider

_PROVIDERS: Dict[str, Type[PaymentProviderBase]] = {
    "stripe": StripeProvider,
    # "paypal": PayPalProvider,
}


def get_provider(name: str) -> PaymentProviderBase | None:
    """Return provider instance for name (e.g. 'stripe')."""
    cls = _PROVIDERS.get(name)
    if not cls:
        return None
    return cls()
