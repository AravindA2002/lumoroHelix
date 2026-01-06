from typing import List, Dict, Optional
import chromadb
from chromadb.config import Settings as ChromaSettings
from app.services.base_service import BaseService
from app.core.exceptions import StorageException
from app.config import get_settings

settings = get_settings()


class ChromaService(BaseService):
    """
    Service for vector storage and similarity search using ChromaDB.
    Uses embedded/persistent client for local storage.
    """
    
    def __init__(self):
        super().__init__()
        self.client = None
        self.collection = None
        self. collection_name = settings.CHROMA_COLLECTION_NAME
    
    async def initialize(self) -> None:
        """Initialize ChromaDB client and collection using embedded mode."""
        try:
            self.logger.info("Initializing ChromaDB (Embedded Mode)")
            
            # Create PersistentClient for embedded/local storage
            self.client = chromadb.PersistentClient(
                path="./chroma_data",
                settings=ChromaSettings(
                    anonymized_telemetry=False,
                    allow_reset=True
                )
            )
            
            # Get or create collection
            self.collection = self.client.get_or_create_collection(
                name=self.collection_name,
                metadata={
                    "description": "HelixCortex memory storage",
                    "dimension": settings.EMBEDDING_DIMENSION
                }
            )
            
            self._initialized = True
            self.logger.info(f"ChromaDB initialized (Embedded) with collection: {self.collection_name}")
            
        except Exception as e:
            self.logger.error(f"Failed to initialize ChromaDB: {e}")
            raise StorageException(
                message="Failed to initialize vector storage",
                details={"error": str(e)}
            )
    
    async def health_check(self) -> bool:
        """Check if ChromaDB is healthy."""
        try:
            if not self._initialized or self.client is None:
                return False
            
            # Try to count items in collection
            self.collection.count()
            return True
            
        except Exception as e:
            self.logger.error(f"ChromaDB health check failed: {e}")
            return False
    
    async def store_memory(
        self,
        atom_id: str,
        embedding: List[float],
        content: str,
        metadata: Dict
    ) -> bool:
        """Store a memory atom with its embedding."""
        if not self._initialized:
            raise StorageException("ChromaDB service not initialized")
        
        try:
            self.collection.add(
                ids=[atom_id],
                embeddings=[embedding],
                documents=[content],
                metadatas=[metadata]
            )
            
            self.logger.debug(f"Stored memory: {atom_id}")
            return True
            
        except Exception as e:
            self.logger.error(f"Failed to store memory {atom_id}: {e}")
            raise StorageException(
                message="Failed to store memory in vector database",
                details={"atom_id": atom_id, "error": str(e)}
            )
    
    async def search_similar(
        self,
        query_embedding: List[float],
        top_k: int = 10,
        filter_metadata: Optional[Dict] = None
    ) -> Dict:
        """Search for similar memories using vector similarity."""
        if not self._initialized:
            raise StorageException("ChromaDB service not initialized")
        
        try:
            query_params = {
                "query_embeddings": [query_embedding],
                "n_results": top_k,
                "include": ["documents", "metadatas", "distances"]
            }
            
            if filter_metadata:
                query_params["where"] = filter_metadata
            
            results = self.collection.query(**query_params)
            
            self.logger.debug(f"Found {len(results['ids'][0])} similar memories")
            return results
            
        except Exception as e:
            self.logger.error(f"Failed to search memories: {e}")
            raise StorageException(
                message="Failed to search vector database",
                details={"top_k": top_k, "error": str(e)}
            )
    
    async def get_by_id(self, atom_id: str) -> Optional[Dict]:
        """Retrieve a specific memory by ID."""
        if not self._initialized:
            raise StorageException("ChromaDB service not initialized")
        
        try:
            result = self.collection.get(
                ids=[atom_id],
                include=["documents", "metadatas", "embeddings"]
            )
            
            if not result['ids']:
                return None
            
            return result
            
        except Exception as e:
            self.logger.error(f"Failed to get memory {atom_id}: {e}")
            raise StorageException(
                message="Failed to retrieve memory",
                details={"atom_id": atom_id, "error": str(e)}
            )
    
    async def count(self) -> int:
        """Get total number of memories stored."""
        if not self._initialized:
            raise StorageException("ChromaDB service not initialized")
        
        try:
            return self.collection.count()
        except Exception as e:
            self.logger.error(f"Failed to count memories: {e}")
            return 0
    
    async def delete_memory(self, atom_id: str) -> bool:
        """Delete a memory by ID."""
        if not self._initialized:
            raise StorageException("ChromaDB service not initialized")
        
        try:
            self.collection.delete(ids=[atom_id])
            self.logger.debug(f"Deleted memory: {atom_id}")
            return True
            
        except Exception as e:
            self.logger.error(f"Failed to delete memory {atom_id}: {e}")
            raise StorageException(
                message="Failed to delete memory",
                details={"atom_id": atom_id, "error": str(e)}
            )
    
    async def cleanup(self) -> None:
        """Cleanup resources."""
        self.client = None
        self. collection = None
        await super().cleanup()