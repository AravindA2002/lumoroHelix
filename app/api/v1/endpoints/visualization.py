from fastapi import APIRouter, Depends, HTTPException, status, Query
from app.models.memory import HelixVisualizationResponse
from app.services.memory_service import MemoryService
from app.visualization.helix_visualizer import HelixVisualizer
from app.api.v1.dependencies import get_memory_service, get_helix_visualizer
from loguru import logger

router = APIRouter()


@router.get(
    "/visualization/helix",
    response_model=HelixVisualizationResponse,
    tags=["Visualization"]
)
async def get_helix_visualization(
    limit: int = Query(default=100, ge=1, le=500, description="Max nodes to visualize"),
    memory_service: MemoryService = Depends(get_memory_service),
    visualizer: HelixVisualizer = Depends(get_helix_visualizer)
):
    """
    Generate 3D visualization of the helix memory structure.
    
    Returns interactive Plotly visualization data showing:
    - Memory atoms positioned in 3D helix
    - Color-coded strands
    - Sequential links along strands
    - Cross-links between strands
    - Semantic links between related memories
    
    Args:
        limit: Maximum number of nodes to include (default: 100)
        
    Returns:
        Visualization data in Plotly format
    """
    try:
        logger.info(f"API: Generating helix visualization (limit: {limit})")
        
        # Get total memories
        total_memories = await memory_service.get_total_memories()
        
        # Generate visualization
        viz_data = await visualizer.generate_visualization(limit=limit)
        
        return HelixVisualizationResponse(
            success=True,
            total_atoms=total_memories,
            visualization_data=viz_data,
            message=f"Visualization generated for {min(limit, total_memories)} atoms"
        )
        
    except Exception as e:
        logger.error(f"Failed to generate visualization: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail={"message": "Failed to generate visualization"}
        )


@router.get(
    "/visualization/stats",
    tags=["Visualization"]
)
async def get_memory_stats(
    memory_service: MemoryService = Depends(get_memory_service)
):
    """
    Get statistics about the memory system.
    
    Returns:
        Statistics including total memories, health status, etc.
    """
    try:
        total = await memory_service.get_total_memories()
        health = await memory_service.health_check()
        
        return {
            "total_memories": total,
            "services_health": health,
            "system_status": "operational" if all(health.values()) else "degraded"
        }
        
    except Exception as e:
        logger. error(f"Failed to get stats: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail={"message": "Failed to retrieve statistics"}
        )