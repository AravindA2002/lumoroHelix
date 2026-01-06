from fastapi import APIRouter, Depends, Request
from fastapi.responses import HTMLResponse
from app.services.memory_service import MemoryService
from app.visualization.helix_visualizer import HelixVisualizer
from app.api.v1.dependencies import get_memory_service, get_helix_visualizer
import json

router = APIRouter()

@router.get("/dashboard", response_class=HTMLResponse, tags=["Visualization"])
async def get_dashboard(
    request: Request,
    memory_service: MemoryService = Depends(get_memory_service),
    visualizer: HelixVisualizer = Depends(get_helix_visualizer)
):
    """
    Interactive 3D visualization dashboard for the helix structure.
    """
    
    # Get visualization data
    viz_data = await visualizer.generate_visualization(limit=100)
    total_memories = await memory_service.get_total_memories()
    
    # Count connections
    cross_links = 0
    semantic_links = 0
    for trace in viz_data.get('data', []):
        if trace. get('name') == 'Cross Links':
            cross_links = len([x for x in trace.get('x', []) if x is not None]) // 2
        elif trace. get('name') == 'Semantic Links':
            semantic_links = len([x for x in trace.get('x', []) if x is not None]) // 2
    
    html_content = f"""
    <! DOCTYPE html>
    <html>
    <head>
        <title>HelixCortex Dashboard</title>
        <script src="https://cdn.plot. ly/plotly-2.26.0.min.js"></script>
        <style>
            body {{
                margin: 0;
                padding: 20px;
                font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
                background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            }}
            .container {{
                max-width: 1400px;
                margin: 0 auto;
                background: white;
                padding: 30px;
                border-radius: 15px;
                box-shadow: 0 10px 40px rgba(0,0,0,0.2);
            }}
            h1 {{
                text-align: center;
                color: #333;
                margin-bottom: 10px;
                font-size: 42px;
            }}
            .subtitle {{
                text-align: center;
                color: #666;
                margin-bottom: 30px;
                font-size: 18px;
            }}
            #plotDiv {{
                width: 100%;
                height: 700px;
                margin: 20px 0;
            }}
            .stats {{
                display: grid;
                grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
                gap: 15px;
                margin: 20px 0;
            }}
            .stat-card {{
                background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
                color: white;
                padding: 25px;
                border-radius: 10px;
                text-align: center;
                transition: transform 0.3s;
            }}
            .stat-card:hover {{
                transform: translateY(-5px);
            }}
            .stat-number {{
                font-size: 48px;
                font-weight: bold;
                margin-bottom: 5px;
            }}
            . stat-label {{
                font-size: 16px;
                opacity: 0.9;
            }}
            .legend {{
                margin-top: 20px;
                padding: 20px;
                background: #f8f9fa;
                border-radius: 8px;
            }}
            .legend-item {{
                display: inline-block;
                margin: 10px 15px;
            }}
            .legend-color {{
                display: inline-block;
                width: 20px;
                height: 20px;
                margin-right: 8px;
                vertical-align: middle;
                border-radius: 3px;
            }}
            .refresh-btn {{
                display: block;
                margin: 20px auto;
                padding: 12px 30px;
                background: #667eea;
                color: white;
                border: none;
                border-radius: 5px;
                font-size: 16px;
                cursor: pointer;
                transition: background 0.3s;
            }}
            .refresh-btn:hover {{
                background: #764ba2;
            }}
        </style>
    </head>
    <body>
        <div class="container">
            <h1>🧬 HelixCortex Dashboard</h1>
            <p class="subtitle">Interactive 3D Memory Structure Visualization</p>
            
            <div class="stats">
                <div class="stat-card">
                    <div class="stat-number">{total_memories}</div>
                    <div class="stat-label">Total Memories</div>
                </div>
                <div class="stat-card" style="background: linear-gradient(135deg, #f093fb 0%, #f5576c 100%);">
                    <div class="stat-number">2</div>
                    <div class="stat-label">DNA Strands</div>
                </div>
                <div class="stat-card" style="background: linear-gradient(135deg, #4facfe 0%, #00f2fe 100%);">
                    <div class="stat-number">{cross_links}</div>
                    <div class="stat-label">Cross Links</div>
                </div>
                <div class="stat-card" style="background: linear-gradient(135deg, #43e97b 0%, #38f9d7 100%);">
                    <div class="stat-number">{semantic_links}</div>
                    <div class="stat-label">Semantic Links</div>
                </div>
            </div>

            <div id="plotDiv"></div>

            <button class="refresh-btn" onclick="location.reload()">🔄 Refresh Visualization</button>

            <div class="legend">
                <h3>📍 Legend</h3>
                <div class="legend-item">
                    <span class="legend-color" style="background: rgb(0, 123, 255);"></span>
                    <strong>Strand 0 (Blue):</strong> Even positions in helix
                </div>
                <div class="legend-item">
                    <span class="legend-color" style="background: rgb(220, 53, 69);"></span>
                    <strong>Strand 1 (Red):</strong> Odd positions in helix
                </div>
                <div class="legend-item">
                    <span class="legend-color" style="background: rgba(150, 150, 150, 0.4);"></span>
                    <strong>Cross Links:</strong> Structural connections between strands
                </div>
                <div class="legend-item">
                    <span class="legend-color" style="background: rgba(255, 193, 7, 0.6);"></span>
                    <strong>Semantic Links:</strong> Content similarity connections
                </div>
            </div>
        </div>

        <script>
            const vizData = {json.dumps(viz_data)};
            
            Plotly.newPlot('plotDiv', vizData.data, vizData.layout, {{
                responsive: true,
                displayModeBar: true,
                displaylogo: false
            }});
        </script>
    </body>
    </html>
    """
    
    return HTMLResponse(content=html_content)