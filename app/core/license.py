"""License key validation for production enforcement."""

import hmac
import hashlib
from typing import TYPE_CHECKING

import httpx

if TYPE_CHECKING:
    from app.config import Settings


class LicenseError(Exception):
    """Raised when license key is missing or invalid."""


def validate_license(settings: "Settings") -> None:
    """
    Validate LICENSE_KEY. Raises LicenseError if enforcement is on and key is
    missing or invalid. Skips check in development when LICENSE_KEY is unset.
    """
    key = (settings.license_key or "").strip()
    is_dev = settings.app_env == "development"

    # Skip in development when no key is set
    if is_dev and not key:
        return

    # Enforcement on: key required in non-dev or when LICENSE_ENFORCE is True
    if settings.license_enforce and not key:
        raise LicenseError("LICENSE_KEY is required in production")

    if not key:
        return

    # Not enforcing and key is set (e.g. production with LICENSE_ENFORCE=false): accept
    if not settings.license_enforce and not is_dev:
        return

    # Remote validation
    if settings.license_validation_url:
        url = settings.license_validation_url.rstrip("/")
        try:
            resp = httpx.get(f"{url}", params={"key": key}, timeout=10.0)
            if resp.status_code != 200:
                raise LicenseError(
                    f"License validation failed (HTTP {resp.status_code})"
                )
        except httpx.RequestError as e:
            raise LicenseError(f"License validation request failed: {e}") from e
        return

    # Local HMAC validation: key format id:signature
    if settings.license_secret:
        if ":" not in key:
            raise LicenseError("Invalid license key format (expected id:signature)")
        customer_id, signature = key.split(":", 1)
        if not customer_id or not signature:
            raise LicenseError("Invalid license key format (expected id:signature)")
        expected = hmac.new(
            settings.license_secret.encode("utf-8"),
            customer_id.encode("utf-8"),
            hashlib.sha256,
        ).hexdigest()
        if not hmac.compare_digest(signature, expected):
            raise LicenseError("Invalid license key")
        return

    # Key set but no remote URL and no secret: require one of them for strict check
    raise LicenseError(
        "LICENSE_KEY is set but neither LICENSE_VALIDATION_URL nor "
        "LICENSE_SECRET is configured; configure one to verify the key"
    )
