"""Top-level API router. Game, vocabulary, statistics and AI routers are added in later phases."""

from fastapi import APIRouter

from app.api.routes import game, health

api_router = APIRouter()
api_router.include_router(health.router)
api_router.include_router(game.router)
