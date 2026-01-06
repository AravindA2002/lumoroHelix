from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager
from loguru import logger
import sys

from app.config import get_settings
from app. api.v1 import api_router
from app.api.v1.dependencies import set_memory_service, set_helix_visualizer
from app.services.embedding_service import EmbeddingService
from app.services.chroma_service import ChromaService
from app.services.neo4j_service import Neo4jService
from app.services.memory_service import MemoryService
from app.visualization.helix_visualizer import HelixVisualizer

settings = get_settings()

# Configure logger
logger.remove()
logger.add(
    sys.stderr,
    format="<green>{time:YYYY-MM-DD HH:mm:ss}</green> | <level>{level: <8}</level> | <cyan>{name}</cyan>:<cyan>{function}</cyan> | <level>{message}</level>",
    level=settings.LOG_LEVEL
)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    Application lifespan manager.
    Handles startup and shutdown events.
    """
    # Startup
    logger.info("=" * 60)
    logger.info(f"Starting {settings.APP_NAME}")
    logger.info(f"Environment: {settings.ENVIRONMENT}")
    logger.info("=" * 60)
    
    try:
        # Initialize services
        logger.info("Initializing services...")
        
        embedding_service = EmbeddingService()
        chroma_service = ChromaService()
        neo4j_service = Neo4jService()
        
        memory_service = MemoryService(
            embedding_service=embedding_service,
            chroma_service=chroma_service,
            neo4j_service=neo4j_service
        )
        
        # Initialize memory service (which initializes all sub-services)
        await memory_service.initialize()
        
        # Initialize visualizer
        helix_visualizer = HelixVisualizer(neo4j_service=neo4j_service)
        
        # Set dependencies
        set_memory_service(memory_service)
        set_helix_visualizer(helix_visualizer)
        
        logger.info("✓ All services initialized successfully")
        logger.info(f"API available at: http://{settings.HOST}:{settings. PORT}{settings.API_V1_PREFIX}")
        logger.info("=" * 60)
        
        # Store services in app state for cleanup
        app.state.memory_service = memory_service
        
        yield
        
    except Exception as e:
        logger.error(f"Failed to start application: {e}")
        raise
    
    # Shutdown
    logger.info("Shutting down application...")
    
    try:
        if hasattr(app. state, 'memory_service'):
            await app.state.memory_service.cleanup()
        logger.info("✓ Cleanup completed")
    except Exception as e:
        logger.error(f"Error during cleanup: {e}")


# Create FastAPI application
app = FastAPI(
    title=settings.APP_NAME,
    description="HelixCortex: A helix-based cognitive memory system with vector storage and graph structure",
    version="0.1.0",
    lifespan=lifespan,
    docs_url=f"{settings.API_V1_PREFIX}/docs",
    redoc_url=f"{settings. API_V1_PREFIX}/redoc",
    openapi_url=f"{settings.API_V1_PREFIX}/openapi.json"
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Configure appropriately for production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include API router
app.include_router(api_router, prefix=settings.API_V1_PREFIX)


@app.get("/")
async def root():
    """Root endpoint with API information."""
    return {
        "name": settings.APP_NAME,
        "version": "0.1.0",
        "status": "operational",
        "docs": f"{settings.API_V1_PREFIX}/docs",
        "health": f"{settings.API_V1_PREFIX}/health"
    }


@app.get("/info")
async def info():
    """Get system information."""
    return {
        "application": settings.APP_NAME,
        "environment": settings.ENVIRONMENT,
        "debug": settings.DEBUG,
        "embedding_model": settings.EMBEDDING_MODEL_NAME,
        "api_version": "v1"
    }


if __name__ == "__main__":
    import uvicorn
    
    uvicorn.run(
        "app.main:app",
        host=settings.HOST,
        port=settings.PORT,
        reload=settings.DEBUG,
        log_level=settings.LOG_LEVEL. lower()
    )