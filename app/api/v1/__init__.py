"""API v1 routes."""

from fastapi import APIRouter

from app.api.v1 import analytics, auth, fraud, refunds, users

api_router = APIRouter()

api_router.include_router(auth.router, prefix="/auth", tags=["auth"])
api_router.include_router(refunds.router, prefix="/refunds", tags=["refunds"])
api_router.include_router(fraud.router, prefix="/fraud", tags=["fraud"])
api_router.include_router(analytics.router, prefix="/analytics", tags=["analytics"])
api_router.include_router(users.router, prefix="/users", tags=["users"])
