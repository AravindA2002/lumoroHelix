from fastapi import APIRouter, Depends, HTTPException, status
from app.models.memory import (
    MemoryQueryRequest,
    MemoryQueryResponse
)
from app.services.memory_service import MemoryService
from app.api.v1. dependencies import get_memory_service
from app.core.exceptions import HelixCortexException
from loguru import logger

router = APIRouter()


@router.post(
    "/query",
    response_model=MemoryQueryResponse,
    tags=["Query"]
)
async def query_memories(
    request: MemoryQueryRequest,
    memory_service: MemoryService = Depends(get_memory_service)
):
    """
    Query memories based on semantic similarity.
    
    The system will:
    1. Generate embedding for the query
    2. Search vector database for similar memories
    3.  Filter by trust threshold
    4. Optionally include connection information
    5. Return ranked results
    
    Args:
        request: Query request with search text and parameters
        
    Returns:
        List of matching memories with optional connections
    """
    try:
        logger.info(f"API: Querying memories: '{request.query_text[:50]}'")
        response = await memory_service.query_memories(request)
        return response
        
    except HelixCortexException as e:
        logger.error(f"Failed to query memories: {e.message}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail={
                "message": e.message,
                "details": e.details
            }
        )
    except Exception as e:
        logger. error(f"Unexpected error querying memories: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail={"message": "An unexpected error occurred"}
        )