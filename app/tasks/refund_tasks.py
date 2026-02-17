"""Background tasks for refund processing (e.g. async payment refund)."""

from app.tasks.celery_app import celery_app


@celery_app.task(bind=True, name="refund.process_refund")
def process_refund_task(
    self,
    refund_id: str,
    provider: str,
    provider_payment_id: str,
    amount_cents: int,
) -> dict:
    """
    Execute payment provider refund in background.
    Called when refund is approved and we want to avoid blocking the API.
    """
    from app.services.payment_providers.registry import get_provider
    prov = get_provider(provider)
    if not prov:
        return {"ok": False, "error": "Provider not found"}
    import asyncio
    try:
        loop = asyncio.get_event_loop()
        result = loop.run_until_complete(
            prov.refund(provider_payment_id, amount_cents)
        )
        return {"ok": True, "refund_id": result}
    except Exception as e:
        return {"ok": False, "error": str(e)}
