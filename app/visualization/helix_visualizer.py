import plotly.graph_objects as go
from typing import List, Dict, Any, Optional
from app.services.neo4j_service import Neo4jService
from loguru import logger


class HelixVisualizer:
    """
    Service for generating 3D visualizations of the helix structure.
    """
    
    def __init__(self, neo4j_service: Neo4jService):
        self. neo4j_service = neo4j_service
        self.logger = logger. bind(service="HelixVisualizer")
    
    async def generate_visualization(self, limit: int = 100) -> Dict[str, Any]:
        """
        Generate 3D helix visualization data.
        
        Args:
            limit: Maximum number of nodes to visualize
            
        Returns:
            Dictionary with Plotly visualization data
        """
        try:
            self.logger.info(f"Generating helix visualization (limit: {limit})")
            
            # Get helix structure from Neo4j
            nodes = await self.neo4j_service.get_helix_structure(limit=limit)
            
            if not nodes:
                return self._empty_visualization()
            
            # Separate nodes by strand
            strand_0_nodes = [n for n in nodes if n. get('strand') == 0]
            strand_1_nodes = [n for n in nodes if n.get('strand') == 1]
            
            traces = []
            
            # Create trace for strand 0
            if strand_0_nodes:
                traces.append(self._create_strand_trace(
                    strand_0_nodes,
                    name='Strand 0',
                    color='rgb(0, 123, 255)',
                    strand=0
                ))
            
            # Create trace for strand 1
            if strand_1_nodes:
                traces.append(self._create_strand_trace(
                    strand_1_nodes,
                    name='Strand 1',
                    color='rgb(220, 53, 69)',
                    strand=1
                ))
            
            # Add cross-links
            cross_link_trace = self._create_cross_links(nodes)
            if cross_link_trace:
                traces.append(cross_link_trace)
            
            # Add semantic links
            semantic_link_trace = self._create_semantic_links(nodes)
            if semantic_link_trace:
                traces. append(semantic_link_trace)
            
            # Create layout
            layout = self._create_layout(len(nodes))
            
            visualization_data = {
                'data': [trace.to_plotly_json() for trace in traces],
                'layout': layout. to_plotly_json()
            }
            
            self.logger.info(f"Visualization generated with {len(nodes)} nodes")
            return visualization_data
            
        except Exception as e:
            self. logger.error(f"Failed to generate visualization: {e}")
            return self._empty_visualization()
    
    def _create_strand_trace(
        self,
        nodes: List[Dict],
        name: str,
        color: str,
        strand: int
    ) -> go. Scatter3d:
        """Create a trace for one strand of the helix."""
        
        # Sort by position
        sorted_nodes = sorted(nodes, key=lambda n: n. get('position', 0))
        
        x = [n['x'] for n in sorted_nodes]
        y = [n['y'] for n in sorted_nodes]
        z = [n['z'] for n in sorted_nodes]
        
        # Create hover text
        hover_text = []
        for n in sorted_nodes:
            content = n.get('content', '')[:100]
            position = n.get('position', 0)
            trust = n.get('trust_score', 1.0)
            text = f"<b>Position:</b> {position}<br>"
            text += f"<b>Strand:</b> {strand}<br>"
            text += f"<b>Trust:</b> {trust:.2f}<br>"
            text += f"<b>Content:</b> {content}..."
            hover_text.append(text)
        
        return go.Scatter3d(
            x=x,
            y=y,
            z=z,
            mode='markers+lines',
            name=name,
            marker=dict(
                size=8,
                color=color,
                opacity=0.8,
                line=dict(color='white', width=0.5)
            ),
            line=dict(
                color=color,
                width=3
            ),
            text=hover_text,
            hoverinfo='text',
            hovertemplate='%{text}<extra></extra>'
        )
    
    def _create_cross_links(self, nodes: List[Dict]) -> Optional[go.Scatter3d]:
        """Create traces for cross-links between strands."""
        
        x_coords, y_coords, z_coords = [], [], []
        
        for node in nodes:
            connections = node.get('connections', [])
            
            for conn in connections:
                if conn.get('relationship') == 'CROSS_LINK':
                    # Add line from source to target
                    x_coords.extend([node['x'], conn['target_x'], None])
                    y_coords. extend([node['y'], conn['target_y'], None])
                    z_coords.extend([node['z'], conn['target_z'], None])
        
        if not x_coords:
            return None
        
        return go.Scatter3d(
            x=x_coords,
            y=y_coords,
            z=z_coords,
            mode='lines',
            name='Cross Links',
            line=dict(
                color='rgba(150, 150, 150, 0.4)',
                width=2
            ),
            hoverinfo='skip',
            showlegend=True
        )
    
    def _create_semantic_links(self, nodes: List[Dict]) -> Optional[go.Scatter3d]:
        """Create traces for semantic links."""
        
        x_coords, y_coords, z_coords = [], [], []
        
        for node in nodes:
            connections = node.get('connections', [])
            
            for conn in connections:
                if conn.get('relationship') == 'SEMANTIC_LINK':
                    x_coords.extend([node['x'], conn['target_x'], None])
                    y_coords. extend([node['y'], conn['target_y'], None])
                    z_coords.extend([node['z'], conn['target_z'], None])
        
        if not x_coords:
            return None
        
        return go. Scatter3d(
            x=x_coords,
            y=y_coords,
            z=z_coords,
            mode='lines',
            name='Semantic Links',
            line=dict(
                color='rgba(255, 193, 7, 0.6)',
                width=3,
                dash='dash'
            ),
            hoverinfo='skip',
            showlegend=True
        )
    
    def _create_layout(self, node_count: int) -> go. Layout:
        """Create the layout for the visualization."""
        
        return go.Layout(
            title=dict(
                text=f'HelixCortex Memory Structure<br><sub>{node_count} Memory Atoms</sub>',
                x=0.5,
                xanchor='center'
            ),
            scene=dict(
                xaxis=dict(
                    title='X',
                    backgroundcolor='rgb(230, 230, 230)',
                    gridcolor='white',
                    showbackground=True
                ),
                yaxis=dict(
                    title='Y',
                    backgroundcolor='rgb(230, 230, 230)',
                    gridcolor='white',
                    showbackground=True
                ),
                zaxis=dict(
                    title='Time (Z-axis)',
                    backgroundcolor='rgb(230, 230, 230)',
                    gridcolor='white',
                    showbackground=True
                ),
                camera=dict(
                    eye=dict(x=1.5, y=1.5, z=1.5),
                    center=dict(x=0, y=0, z=0)
                ),
                aspectmode='manual',
                aspectratio=dict(x=1, y=1, z=1.5)
            ),
            showlegend=True,
            legend=dict(
                x=0.02,
                y=0.98,
                bgcolor='rgba(255, 255, 255, 0.8)',
                bordercolor='rgba(0, 0, 0, 0.2)',
                borderwidth=1
            ),
            hovermode='closest',
            paper_bgcolor='rgb(243, 243, 243)',
            plot_bgcolor='rgb(243, 243, 243)',
            margin=dict(l=0, r=0, t=50, b=0)
        )
    
    def _empty_visualization(self) -> Dict[str, Any]:
        """Return empty visualization when no data available."""
        
        return {
            'data': [],
            'layout': go.Layout(
                title='No Memory Data Available',
                annotations=[
                    dict(
                        text='Store some memories to see the helix visualization',
                        xref='paper',
                        yref='paper',
                        x=0.5,
                        y=0.5,
                        showarrow=False,
                        font=dict(size=16)
                    )
                ]
            ). to_plotly_json()
        }