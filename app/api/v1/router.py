from fastapi import APIRouter
from app.api.v1. endpoints import health, memory, query, visualization, dashboard

api_router = APIRouter()

# Include all endpoint routers
api_router.include_router(
    health.router,
    prefix="",
    tags=["Health"]
)

api_router.include_router(
    memory.router,
    prefix="",
    tags=["Memory"]
)

api_router.include_router(
    query.router,
    prefix="",
    tags=["Query"]
)

api_router.include_router(
    visualization.router,
    prefix="",
    tags=["Visualization"]
)

api_router.include_router(dashboard.router, prefix="", tags=["Dashboard"])