from pydantic_settings import BaseSettings
from pydantic import Field
from functools import lru_cache
from typing import Optional


class Settings(BaseSettings):
    """Application settings with environment-based configuration."""
    
    # Application
    APP_NAME: str = Field(default="HelixCortex")
    APP_VERSION: str = Field(default="0.1.0")
    ENVIRONMENT: str = Field(default="development")
    DEBUG: bool = Field(default=False)
    API_V1_PREFIX: str = Field(default="/api/v1")
    
    # Server Settings
    HOST: str = Field(default="0.0.0. 0")
    PORT: int = Field(default=8080)
    
    # Neo4j
    NEO4J_URI: str = Field(default="bolt://localhost:7687")
    NEO4J_USER: str = Field(default="neo4j")
    NEO4J_PASSWORD: str = Field(default="helixcortex123")
    NEO4J_DATABASE: str = Field(default="neo4j")
    NEO4J_MAX_CONNECTION_LIFETIME: int = Field(default=3600)
    NEO4J_MAX_CONNECTION_POOL_SIZE: int = Field(default=50)
    NEO4J_CONNECTION_TIMEOUT: int = Field(default=30)
    
    # ChromaDB
    CHROMA_HOST: str = Field(default="localhost")
    CHROMA_PORT: int = Field(default=8000)
    CHROMA_COLLECTION_NAME: str = Field(default="helixcortex_memories")
    
    # Embedding
    EMBEDDING_MODEL_NAME: str = Field(default="all-MiniLM-L6-v2")
    EMBEDDING_DIMENSION: int = Field(default=384)
    EMBEDDING_MODEL_CACHE_DIR: str = Field(default="./models")
    
    # Memory System
    DEFAULT_TRUST_SCORE: float = Field(default=1.0, ge=0.0, le=1.0)
    SEMANTIC_SIMILARITY_THRESHOLD: float = Field(default=0.7, ge=0.0, le=1.0)
    DEFAULT_QUERY_RESULTS: int = Field(default=10, ge=1)
    MAX_QUERY_RESULTS: int = Field(default=50, ge=1, le=1000)
    
    # Helix Structure
    HELIX_ATOMS_PER_TURN: int = Field(default=10)
    HELIX_HEIGHT_INCREMENT: float = Field(default=0.5)
    HELIX_RADIUS: float = Field(default=1.0)
    HELIX_STRANDS: int = Field(default=2)
    
    # Logging
    LOG_LEVEL: str = Field(default="INFO")
    
    class Config:
        env_file = ".env"
        case_sensitive = True


@lru_cache()
def get_settings() -> Settings:
    """Get cached settings instance."""
    return Settings()