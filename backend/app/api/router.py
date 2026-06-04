"""
API Router Configuration
"""
from fastapi import APIRouter

from app.api.v1.endpoints import (
    auth, users, products, outfits, tryon, chat, recommendations, search
)

api_router = APIRouter(prefix="/api/v1")

# Include all endpoint routers
api_router.include_router(auth.router)
api_router.include_router(users.router)
api_router.include_router(products.router)
api_router.include_router(outfits.router)
api_router.include_router(tryon.router)
api_router.include_router(chat.router)
api_router.include_router(recommendations.router)
api_router.include_router(search.router)
