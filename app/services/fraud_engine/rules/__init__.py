"""Built-in fraud rules. Import to register with rule engine."""

from app.services.fraud_engine.rules.chargeback_history import (  # noqa: F401
    chargeback_history,
)
from app.services.fraud_engine.rules.first_time_high_value import (  # noqa: F401
    first_time_high_value,
)
from app.services.fraud_engine.rules.high_refund_frequency import (  # noqa: F401
    high_refund_frequency,
)
from app.services.fraud_engine.rules.high_value_refund import (  # noqa: F401
    high_value_refund,
)
from app.services.fraud_engine.rules.ip_mismatch import (  # noqa: F401
    ip_mismatch,
)
from app.services.fraud_engine.rules.multiple_cards import (  # noqa: F401
    multiple_cards,
)
from app.services.fraud_engine.rules.suspicious_geolocation import (  # noqa: F401
    suspicious_geolocation,
)

__all__ = [
    "chargeback_history",
    "first_time_high_value",
    "high_refund_frequency",
    "high_value_refund",
    "ip_mismatch",
    "multiple_cards",
    "suspicious_geolocation",
]
