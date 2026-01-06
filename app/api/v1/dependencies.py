from typing import Optional
from fastapi import Depends
from app.services.memory_service import MemoryService
from app.services.embedding_service import EmbeddingService
from app.services.chroma_service import ChromaService
from app.services.neo4j_service import Neo4jService
from app.visualization.helix_visualizer import HelixVisualizer

# Global service instances (initialized in main.py)
_memory_service: Optional[MemoryService] = None
_helix_visualizer: Optional[HelixVisualizer] = None


def set_memory_service(service: MemoryService):
    """Set the global memory service instance."""
    global _memory_service
    _memory_service = service


def set_helix_visualizer(visualizer: HelixVisualizer):
    """Set the global helix visualizer instance."""
    global _helix_visualizer
    _helix_visualizer = visualizer


async def get_memory_service() -> MemoryService:
    """Dependency to get memory service instance."""
    if _memory_service is None:
        raise RuntimeError("Memory service not initialized")
    return _memory_service


async def get_helix_visualizer() -> HelixVisualizer:
    """Dependency to get helix visualizer instance."""
    if _helix_visualizer is None:
        raise RuntimeError("Helix visualizer not initialized")
    return _helix_visualizer