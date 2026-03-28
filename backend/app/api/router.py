"""Central API router that mounts all endpoint routers."""

from __future__ import annotations

from fastapi import APIRouter

from app.api.endpoints.analytics import router as analytics_router
from app.api.endpoints.auth import router as auth_router
from app.api.endpoints.repositories import router as repositories_router
from app.api.endpoints.reviews import router as reviews_router
from app.api.endpoints.rulesets import router as rulesets_router
from app.api.endpoints.webhooks import router as webhooks_router

api_router = APIRouter(prefix="/api")

api_router.include_router(auth_router)
api_router.include_router(reviews_router)
api_router.include_router(repositories_router)
api_router.include_router(rulesets_router)
api_router.include_router(analytics_router)
api_router.include_router(webhooks_router)
