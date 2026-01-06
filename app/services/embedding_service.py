from typing import List
from sentence_transformers import SentenceTransformer
import torch
from app.services.base_service import BaseService
from app.core.exceptions import EmbeddingException
from app. config import get_settings

settings = get_settings()


class EmbeddingService(BaseService):
    """
    Service for generating embeddings from text.
    Uses sentence-transformers for semantic embeddings.
    """
    
    def __init__(self):
        super().__init__()
        self.model = None
        self.model_name = settings. EMBEDDING_MODEL_NAME
        self.cache_dir = settings.EMBEDDING_MODEL_CACHE_DIR
        self.dimension = settings.EMBEDDING_DIMENSION
    
    async def initialize(self) -> None:
        """Initialize the embedding model."""
        try:
            self.logger.info(f"Loading embedding model: {self.model_name}")
            
            # Load model with caching
            self.model = SentenceTransformer(
                self.model_name,
                cache_folder=self.cache_dir
            )
            
            # Set to evaluation mode
            self.model. eval()
            
            # Use GPU if available
            if torch. cuda.is_available():
                self.model = self.model.to('cuda')
                self.logger.info("Using GPU for embeddings")
            else:
                self.logger.info("Using CPU for embeddings")
            
            self._initialized = True
            self.logger.info("Embedding service initialized successfully")
            
        except Exception as e:
            self.logger.error(f"Failed to initialize embedding service: {e}")
            raise EmbeddingException(
                message="Failed to initialize embedding model",
                details={"model_name": self.model_name, "error": str(e)}
            )
    
    async def health_check(self) -> bool:
        """Check if the embedding service is healthy."""
        try:
            if not self._initialized or self.model is None:
                return False
            
            # Try a simple embedding
            test_embedding = self.model.encode("test")
            return len(test_embedding) == self.dimension
            
        except Exception as e:
            self.logger.error(f"Health check failed: {e}")
            return False
    
    async def create_embedding(self, text: str) -> List[float]:
        """
        Create embedding for a single text.
        
        Args:
            text: Input text to embed
            
        Returns:
            List of floats representing the embedding vector
        """
        if not self._initialized:
            raise EmbeddingException("Embedding service not initialized")
        
        try:
            # Generate embedding
            embedding = self.model.encode(
                text,
                convert_to_numpy=True,
                show_progress_bar=False
            )
            
            return embedding. tolist()
            
        except Exception as e:
            self. logger.error(f"Failed to create embedding: {e}")
            raise EmbeddingException(
                message="Failed to generate embedding",
                details={"text_length": len(text), "error": str(e)}
            )
    
    async def create_embeddings_batch(self, texts: List[str]) -> List[List[float]]:
        """
        Create embeddings for multiple texts in batch.
        More efficient than calling create_embedding multiple times.
        
        Args:
            texts: List of texts to embed
            
        Returns:
            List of embedding vectors
        """
        if not self._initialized:
            raise EmbeddingException("Embedding service not initialized")
        
        try:
            self.logger.info(f"Creating embeddings for {len(texts)} texts")
            
            embeddings = self.model.encode(
                texts,
                convert_to_numpy=True,
                show_progress_bar=False,
                batch_size=32
            )
            
            return embeddings.tolist()
            
        except Exception as e:
            self.logger.error(f"Failed to create batch embeddings: {e}")
            raise EmbeddingException(
                message="Failed to generate batch embeddings",
                details={"batch_size": len(texts), "error": str(e)}
            )
    
    async def cleanup(self) -> None:
        """Cleanup resources."""
        if self.model is not None:
            del self.model
            if torch.cuda.is_available():
                torch.cuda.empty_cache()
        await super().cleanup()