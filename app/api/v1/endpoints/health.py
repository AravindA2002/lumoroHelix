from fastapi import APIRouter, Depends
from app.models.memory import HealthResponse
from app.services.memory_service import MemoryService
from app.api.v1.dependencies import get_memory_service
from app.config import get_settings
from datetime import datetime

settings = get_settings()
router = APIRouter()


@router.get("/health", response_model=HealthResponse, tags=["Health"])
async def health_check(
    memory_service: MemoryService = Depends(get_memory_service)
):
    """
    Check the health of all system components.
    
    Returns:
        Health status of all services
    """
    services = await memory_service.health_check()
    
    # Overall status is healthy if all services are healthy
    all_healthy = all(services.values())
    status = "healthy" if all_healthy else "degraded"
    
    return HealthResponse(
        status=status,
        services=services,
        version=settings.APP_VERSION if hasattr(settings, 'APP_VERSION') else "0.1.0",
        timestamp=datetime.utcnow()
    )


@router.get("/ping", tags=["Health"])
async def ping():
    """Simple ping endpoint to check if API is responsive."""
    return {"status": "ok", "message": "pong"}