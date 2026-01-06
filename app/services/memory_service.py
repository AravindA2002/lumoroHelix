from typing import List, Dict, Optional
from datetime import datetime
from app.services.base_service import BaseService
from app. services.embedding_service import EmbeddingService
from app.services.chroma_service import ChromaService
from app.services.neo4j_service import Neo4jService
from app.models.memory import (
    CognitiveAtom,
    Connection,
    MemoryStoreRequest,
    MemoryStoreResponse,
    MemoryQueryRequest,
    MemoryQueryResponse
)
from app.core.exceptions import HelixCortexException, MemoryNotFoundException
from app.config import get_settings

settings = get_settings()


class MemoryService(BaseService):
    """
    Main orchestrator service that coordinates all memory operations.
    Integrates embedding, storage, and graph services.
    """
    
    def __init__(
        self,
        embedding_service: EmbeddingService,
        chroma_service: ChromaService,
        neo4j_service: Neo4jService
    ):
        super().__init__()
        self.embedding_service = embedding_service
        self. chroma_service = chroma_service
        self.neo4j_service = neo4j_service
    
    async def initialize(self) -> None:
        """Initialize all sub-services."""
        try:
            self.logger.info("Initializing Memory Service")
            
            # Initialize all services
            await self.embedding_service.initialize()
            await self.chroma_service.initialize()
            await self.neo4j_service.initialize()
            
            self._initialized = True
            self.logger.info("Memory Service initialized successfully")
            
        except Exception as e:
            self.logger.error(f"Failed to initialize Memory Service: {e}")
            raise HelixCortexException(
                message="Failed to initialize memory system",
                details={"error": str(e)}
            )
    
    async def health_check(self) -> Dict[str, bool]:
        """Check health of all services."""
        return {
            "embedding": await self.embedding_service.health_check(),
            "storage": await self.chroma_service.health_check(),
            "graph": await self.neo4j_service.health_check()
        }
    
    async def store_memory(self, request: MemoryStoreRequest) -> MemoryStoreResponse:
        """
        Store a new memory atom.
        
        Process:
        1. Create CognitiveAtom
        2. Generate embedding
        3. Store in ChromaDB
        4. Store in Neo4j helix
        5. Create semantic links to similar memories
        
        Args:
            request: Memory store request
            
        Returns:
            MemoryStoreResponse with stored atom details
        """
        if not self._initialized:
            raise HelixCortexException("Memory service not initialized")
        
        try:
            self.logger.info(f"Storing new memory: {request.content[:50]}...")
            
            # Create CognitiveAtom
            atom = CognitiveAtom(
                content=request.content,
                metadata=request.metadata or {},
                source=request.source,
                trust_score=request.trust_score or settings.DEFAULT_TRUST_SCORE,
                timestamp=datetime.utcnow()
            )
            
            # Generate embedding
            self.logger.debug("Generating embedding")
            embedding = await self.embedding_service.create_embedding(atom. content)
            
            # Prepare metadata for storage
            storage_metadata = {
                "source": atom.source,
                "trust_score": atom.trust_score,
                "timestamp": atom. timestamp.isoformat(),
                **atom.metadata
            }
            
            # Store in ChromaDB
            self.logger.debug("Storing in vector database")
            await self.chroma_service.store_memory(
                atom_id=atom.id,
                embedding=embedding,
                content=atom.content,
                metadata=storage_metadata
            )
            
            # Store in Neo4j helix
            self.logger.debug("Storing in graph database")
            position, strand = await self.neo4j_service.store_atom_in_helix(
                atom_id=atom.id,
                content=atom.content,
                metadata=atom.metadata,
                trust_score=atom.trust_score,
                timestamp=atom.timestamp.isoformat()
            )
            
            # Create semantic links to similar memories
            await self._create_semantic_links(atom. id, embedding)
            
            self.logger. info(f"Memory stored successfully: {atom.id}")
            
            return MemoryStoreResponse(
                success=True,
                atom=atom,
                position=position,
                strand=strand,
                message=f"Memory stored at position {position}, strand {strand}"
            )
            
        except Exception as e:
            self.logger.error(f"Failed to store memory: {e}")
            raise HelixCortexException(
                message="Failed to store memory",
                details={"error": str(e)}
            )
    
    async def _create_semantic_links(
        self,
        atom_id: str,
        embedding: List[float],
        top_k: int = 5
    ) -> None:
        """
        Create semantic links to similar existing memories.
        
        Args:
            atom_id: ID of the new atom
            embedding: Embedding vector of the new atom
            top_k: Number of similar memories to link to
        """
        try:
            # Find similar memories
            results = await self.chroma_service.search_similar(
                query_embedding=embedding,
                top_k=top_k + 1  # +1 because it might include itself
            )
            
            # Create links to similar memories above threshold
            for i, (result_id, distance) in enumerate(zip(
                results['ids'][0],
                results['distances'][0]
            )):
                # Skip self
                if result_id == atom_id:
                    continue
                
                # Convert distance to similarity (cosine distance -> similarity)
                similarity = 1.0 - distance
                
                # Only create link if above threshold
                if similarity >= settings.SEMANTIC_SIMILARITY_THRESHOLD:
                    await self.neo4j_service. create_semantic_link(
                        source_id=atom_id,
                        target_id=result_id,
                        weight=similarity,
                        similarity=similarity
                    )
                    self.logger.debug(
                        f"Created semantic link: {atom_id} -> {result_id} "
                        f"(similarity: {similarity:.3f})"
                    )
            
        except Exception as e:
            # Non-critical error, just log it
            self.logger.warning(f"Failed to create semantic links: {e}")
    
    async def query_memories(self, request: MemoryQueryRequest) -> MemoryQueryResponse:
        """
        Query memories based on semantic similarity.
        
        Args:
            request: Memory query request
            
        Returns:
            MemoryQueryResponse with matching memories
        """
        if not self._initialized:
            raise HelixCortexException("Memory service not initialized")
        
        try:
            self.logger. info(f"Querying memories: {request.query_text[:50]}...")
            
            # Generate query embedding
            query_embedding = await self.embedding_service.create_embedding(
                request.query_text
            )
            
            # Search in ChromaDB
            results = await self.chroma_service.search_similar(
                query_embedding=query_embedding,
                top_k=min(request.top_k, settings.MAX_QUERY_RESULTS)
            )
            
            # Build CognitiveAtom objects from results
            atoms = []
            atom_ids = []
            
            for i, atom_id in enumerate(results['ids'][0]):
                metadata = results['metadatas'][0][i]
                
                # Filter by trust score
                trust_score = float(metadata. get('trust_score', 1.0))
                if trust_score < request.trust_threshold:
                    continue
                
                # Extract timestamp
                timestamp_str = metadata.pop('timestamp', None)
                
                timestamp = (
                    datetime.fromisoformat(timestamp_str)
                    if timestamp_str else datetime.utcnow()
                )
                
                # Create CognitiveAtom
                atom = CognitiveAtom(
                    id=atom_id,
                    content=results['documents'][0][i],
                    metadata=metadata,
                    timestamp=timestamp,
                    source=metadata.get('source'),
                    trust_score=trust_score
                )
                
                atoms. append(atom)
                atom_ids.append(atom_id)
            
            # Get connections if requested
            connections = []
            if request.include_connections and atom_ids:
                connections = await self._get_connections_for_atoms(atom_ids)
            
            self.logger.info(f"Found {len(atoms)} matching memories")
            
            return MemoryQueryResponse(
                success=True,
                query=request.query_text,
                results=atoms,
                connections=connections,
                total_found=len(atoms),
                message=f"Found {len(atoms)} matching memories"
            )
            
        except Exception as e:
            self.logger.error(f"Failed to query memories: {e}")
            raise HelixCortexException(
                message="Failed to query memories",
                details={"query": request.query_text, "error": str(e)}
            )
    
    async def _get_connections_for_atoms(self, atom_ids: List[str]) -> List[Connection]:
        """Get connections between a set of atoms."""
        connections = []
        
        try:
            for atom_id in atom_ids:
                atom_connections = await self.neo4j_service.get_atom_connections(atom_id)
                
                for conn in atom_connections:
                    # Only include connections within the result set
                    if conn['target_id'] in atom_ids:
                        connections.append(Connection(
                            source_id=atom_id,
                            target_id=conn['target_id'],
                            connection_type=conn['relationship'],
                            weight=conn. get('weight', 1.0)
                        ))
        
        except Exception as e:
            self.logger.warning(f"Failed to get connections: {e}")
        
        return connections
    
    async def get_memory_by_id(self, atom_id: str) -> Optional[CognitiveAtom]:
        """Retrieve a specific memory by ID."""
        if not self._initialized:
            raise HelixCortexException("Memory service not initialized")
        
        try:
            result = await self.chroma_service.get_by_id(atom_id)
            
            if not result or not result['ids']:
                raise MemoryNotFoundException(
                    message=f"Memory not found: {atom_id}",
                    details={"atom_id": atom_id}
                )
            
            metadata = result['metadatas'][0]
            timestamp_str = metadata.pop('timestamp', None)
            timestamp = (
                datetime.fromisoformat(timestamp_str)
                if timestamp_str else datetime.utcnow()
            )
            
            atom = CognitiveAtom(
                id=result['ids'][0],
                content=result['documents'][0],
                metadata=metadata,
                timestamp=timestamp,
                source=metadata.get('source'),
                trust_score=float(metadata.get('trust_score', 1.0))
            )
            
            return atom
            
        except MemoryNotFoundException:
            raise
        except Exception as e:
            self.logger.error(f"Failed to get memory by ID: {e}")
            raise HelixCortexException(
                message="Failed to retrieve memory",
                details={"atom_id": atom_id, "error": str(e)}
            )
    
    async def get_total_memories(self) -> int:
        """Get total count of stored memories."""
        try:
            return await self.chroma_service.count()
        except Exception as e:
            self.logger.error(f"Failed to count memories: {e}")
            return 0
    
    async def cleanup(self) -> None:
        """Cleanup all services."""
        await self.embedding_service.cleanup()
        await self.chroma_service.cleanup()
        await self.neo4j_service.cleanup()
        await super().cleanup()