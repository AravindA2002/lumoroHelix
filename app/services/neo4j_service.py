from typing import List, Dict, Tuple, Optional
from neo4j import AsyncGraphDatabase, AsyncDriver
import math
from app.services.base_service import BaseService
from app. core.exceptions import GraphException
from app.config import get_settings

settings = get_settings()


class Neo4jService(BaseService):
    """
    Service for managing the helix graph structure in Neo4j.
    Handles spatial arrangement and connections between memory atoms.
    """
    
    def __init__(self):
        super().__init__()
        self.driver: Optional[AsyncDriver] = None
    
    async def initialize(self) -> None:
        """Initialize Neo4j driver and setup constraints."""
        try:
            self.logger.info("Initializing Neo4j connection")
            
            # Create driver
            self.driver = AsyncGraphDatabase.driver(
                settings. NEO4J_URI,
                auth=(settings.NEO4J_USER, settings.NEO4J_PASSWORD)
            )
            
            # Verify connectivity
            await self.driver.verify_connectivity()
            
            # Setup database constraints and indexes
            await self._setup_database()
            
            self._initialized = True
            self.logger.info("Neo4j service initialized successfully")
            
        except Exception as e:
            self.logger.error(f"Failed to initialize Neo4j: {e}")
            raise GraphException(
                message="Failed to initialize graph database",
                details={"uri": settings.NEO4J_URI, "error": str(e)}
            )
    
    async def _setup_database(self) -> None:
        """Setup database constraints and indexes."""
        async with self.driver.session(database=settings.NEO4J_DATABASE) as session:
            # Create uniqueness constraint on atom ID
            await session.run("""
                CREATE CONSTRAINT atom_id_unique IF NOT EXISTS
                FOR (a:CognitiveAtom) REQUIRE a.id IS UNIQUE
            """)
            
            # Create index on position for faster queries
            await session.run("""
                CREATE INDEX atom_position IF NOT EXISTS
                FOR (a:CognitiveAtom) ON (a.position)
            """)
            
            self.logger.info("Database constraints and indexes created")
    
    async def health_check(self) -> bool:
        """Check if Neo4j is healthy."""
        try:
            if not self._initialized or self.driver is None:
                return False
            
            await self.driver.verify_connectivity()
            return True
            
        except Exception as e:
            self.logger.error(f"Neo4j health check failed: {e}")
            return False
    
    async def store_atom_in_helix(
        self,
        atom_id: str,
        content: str,
        metadata: Dict,
        trust_score: float,
        timestamp: str
    ) -> Tuple[int, int]:
        """
        Store atom as a node in the helix structure.
        Automatically calculates position and creates connections.
        
        Args:
            atom_id: Unique identifier
            content: Memory content
            metadata: Additional metadata
            trust_score: Trust score (0-1)
            timestamp: ISO timestamp
            
        Returns:
            Tuple of (position, strand)
        """
        if not self._initialized:
            raise GraphException("Neo4j service not initialized")
        
        try:
            async with self.driver.session(database=settings.NEO4J_DATABASE) as session:
                # Get current count to determine position
                result = await session.run("""
                    MATCH (a:CognitiveAtom)
                    RETURN count(a) as count
                """)
                record = await result.single()
                count = record["count"]
                
                # Calculate helix position
                position = count
                strand = position % settings. HELIX_STRANDS
                
                # Calculate 3D coordinates
                coords = self._calculate_helix_coordinates(position)
                
                # Create the node
                await session.run("""
                    CREATE (a:CognitiveAtom {
                        id: $atom_id,
                        content: $content,
                        position: $position,
                        strand: $strand,
                        trust_score: $trust_score,
                        timestamp: $timestamp,
                        x: $x,
                        y: $y,
                        z: $z,
                        metadata: $metadata
                    })
                """,
                    atom_id=atom_id,
                    content=content,
                    position=position,
                    strand=strand,
                    trust_score=trust_score,
                    timestamp=timestamp,
                    x=coords['x'],
                    y=coords['y'],
                    z=coords['z'],
                    metadata=str(metadata)
                )
                
                # Create helix connections
                await self._create_helix_connections(session, atom_id, position, strand, count)
                
                self.logger.debug(f"Stored atom in helix: {atom_id} at position {position}")
                return position, strand
                
        except Exception as e:
            self. logger.error(f"Failed to store atom in helix: {e}")
            raise GraphException(
                message="Failed to store atom in graph",
                details={"atom_id": atom_id, "error": str(e)}
            )
    
    def _calculate_helix_coordinates(self, position: int) -> Dict[str, float]:
        """Calculate 3D coordinates for helix position."""
        angle = position * (2 * math.pi / settings. HELIX_ATOMS_PER_TURN)
        
        return {
            'x': settings.HELIX_RADIUS * math.cos(angle),
            'y': settings. HELIX_RADIUS * math. sin(angle),
            'z': position * settings.HELIX_HEIGHT_INCREMENT
        }
    
    async def _create_helix_connections(
        self,
        session,
        atom_id: str,
        position: int,
        strand: int,
        total_count: int
    ) -> None:
        """Create structural connections in the helix."""
        
        # Connect to previous atom on same strand (sequential link)
        if total_count >= settings.HELIX_STRANDS:
            await session.run("""
                MATCH (a:CognitiveAtom {id: $atom_id})
                MATCH (b:CognitiveAtom {position: $prev_pos, strand: $strand})
                CREATE (a)-[:SEQUENTIAL_LINK {weight: 1.0, type: 'sequential'}]->(b)
            """,
                atom_id=atom_id,
                prev_pos=position - settings.HELIX_STRANDS,
                strand=strand
            )
        
        # Connect to adjacent atom on opposite strand (cross-link)
        if total_count >= 1:
            await session.run("""
                MATCH (a:CognitiveAtom {id: $atom_id})
                MATCH (b:CognitiveAtom {position: $prev_pos})
                WHERE b.strand <> $strand
                CREATE (a)-[:CROSS_LINK {weight: 0.8, type: 'cross_link'}]->(b)
            """,
                atom_id=atom_id,
                prev_pos=position - 1,
                strand=strand
            )
    
    async def create_semantic_link(
        self,
        source_id: str,
        target_id: str,
        weight: float,
        similarity: float
    ) -> None:
        """
        Create a semantic connection between atoms based on similarity.
        
        Args:
            source_id: Source atom ID
            target_id: Target atom ID
            weight: Connection weight
            similarity: Similarity score
        """
        if not self._initialized:
            raise GraphException("Neo4j service not initialized")
        
        try:
            async with self.driver.session(database=settings.NEO4J_DATABASE) as session:
                await session.run("""
                    MATCH (a:CognitiveAtom {id: $source_id})
                    MATCH (b:CognitiveAtom {id: $target_id})
                    MERGE (a)-[r:SEMANTIC_LINK]->(b)
                    SET r.weight = $weight,
                        r.similarity = $similarity,
                        r.type = 'semantic'
                """,
                    source_id=source_id,
                    target_id=target_id,
                    weight=weight,
                    similarity=similarity
                )
                
                self. logger.debug(f"Created semantic link: {source_id} -> {target_id}")
                
        except Exception as e:
            self.logger.error(f"Failed to create semantic link: {e}")
            raise GraphException(
                message="Failed to create semantic connection",
                details={"source": source_id, "target": target_id, "error": str(e)}
            )
    
    async def get_helix_structure(self, limit: int = 100) -> List[Dict]:
        """
        Retrieve helix structure for visualization.
        
        Args:
            limit: Maximum number of nodes to retrieve
            
        Returns:
            List of nodes with their connections
        """
        if not self._initialized:
            raise GraphException("Neo4j service not initialized")
        
        try:
            async with self.driver.session(database=settings.NEO4J_DATABASE) as session:
                result = await session.run("""
                    MATCH (a:CognitiveAtom)
                    OPTIONAL MATCH (a)-[r]->(b:CognitiveAtom)
                    WITH a, collect({
                        target_id: b.id,
                        target_position: b.position,
                        target_x: b.x,
                        target_y: b.y,
                        target_z: b.z,
                        relationship: type(r),
                        weight: r.weight
                    }) as connections
                    RETURN a, connections
                    ORDER BY a.position
                    LIMIT $limit
                """, limit=limit)
                
                nodes = []
                async for record in result:
                    node_data = dict(record["a"])
                    node_data["connections"] = [
                        conn for conn in record["connections"] 
                        if conn["target_id"] is not None
                    ]
                    nodes.append(node_data)
                
                self.logger.info(f"Retrieved {len(nodes)} nodes for visualization")
                return nodes
                
        except Exception as e:
            self.logger.error(f"Failed to get helix structure: {e}")
            raise GraphException(
                message="Failed to retrieve helix structure",
                details={"error": str(e)}
            )
    
    async def get_atom_connections(self, atom_id: str) -> List[Dict]:
        """Get all connections for a specific atom."""
        if not self._initialized:
            raise GraphException("Neo4j service not initialized")
        
        try:
            async with self.driver.session(database=settings.NEO4J_DATABASE) as session:
                result = await session.run("""
                    MATCH (a:CognitiveAtom {id: $atom_id})-[r]->(b:CognitiveAtom)
                    RETURN b.id as target_id, type(r) as relationship, r. weight as weight
                """, atom_id=atom_id)
                
                connections = []
                async for record in result:
                    connections.append(dict(record))
                
                return connections
                
        except Exception as e:
            self.logger. error(f"Failed to get atom connections: {e}")
            raise GraphException(
                message="Failed to retrieve connections",
                details={"atom_id": atom_id, "error": str(e)}
            )
    
    async def cleanup(self) -> None:
        """Cleanup resources."""
        if self.driver:
            await self.driver.close()
        await super().cleanup()