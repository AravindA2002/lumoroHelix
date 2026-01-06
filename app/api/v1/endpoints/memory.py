from fastapi import APIRouter, Depends, HTTPException, status
from typing import Optional
from app.models.memory import (
    MemoryStoreRequest,
    MemoryStoreResponse,
    CognitiveAtom
)
from app.services.memory_service import MemoryService
from app.api.v1. dependencies import get_memory_service
from app.core.exceptions import HelixCortexException, MemoryNotFoundException
from loguru import logger

router = APIRouter()


@router.post(
    "/memories",
    response_model=MemoryStoreResponse,
    status_code=status.HTTP_201_CREATED,
    tags=["Memory"]
)
async def store_memory(
    request: MemoryStoreRequest,
    memory_service: MemoryService = Depends(get_memory_service)
):
    """
    Store a new memory in the HelixCortex system. 
    
    The memory will be:
    1. Converted to a CognitiveAtom
    2. Embedded using sentence transformers
    3. Stored in vector database (ChromaDB)
    4. Positioned in the helix structure (Neo4j)
    5. Linked to similar memories
    
    Args:
        request: Memory storage request with content and metadata
        
    Returns:
        Response with stored memory details including position and strand
    """
    try:
        logger.info(f"API: Storing new memory")
        response = await memory_service.store_memory(request)
        return response
        
    except HelixCortexException as e:
        logger.error(f"Failed to store memory: {e. message}")
        raise HTTPException(
            status_code=status. HTTP_500_INTERNAL_SERVER_ERROR,
            detail={
                "message": e.message,
                "details": e.details
            }
        )
    except Exception as e:
        logger.error(f"Unexpected error storing memory: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail={"message": "An unexpected error occurred"}
        )


@router. get(
    "/memories/{atom_id}",
    response_model=CognitiveAtom,
    tags=["Memory"]
)
async def get_memory(
    atom_id: str,
    memory_service: MemoryService = Depends(get_memory_service)
):
    """
    Retrieve a specific memory by its ID. 
    
    Args:
        atom_id: Unique identifier of the memory atom
        
    Returns:
        The CognitiveAtom with all its details
    """
    try:
        logger.info(f"API: Retrieving memory {atom_id}")
        atom = await memory_service.get_memory_by_id(atom_id)
        return atom
        
    except MemoryNotFoundException as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={
                "message": e.message,
                "details": e.details
            }
        )
    except Exception as e:
        logger.error(f"Unexpected error retrieving memory: {e}")
        raise HTTPException(
            status_code=status. HTTP_500_INTERNAL_SERVER_ERROR,
            detail={"message": "An unexpected error occurred"}
        )


@router.get(
    "/memories/count",
    tags=["Memory"]
)
async def get_memory_count(
    memory_service: MemoryService = Depends(get_memory_service)
):
    """
    Get the total count of stored memories.
    
    Returns:
        Total number of memories in the system
    """
    try:
        count = await memory_service.get_total_memories()
        return {
            "total_memories": count,
            "message": f"System contains {count} memories"
        }
    except Exception as e:
        logger.error(f"Error getting memory count: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail={"message": "Failed to get memory count"}
        )