"""
FRIDAY 3D Visualizer -- Holographic data projection.

Generates interactive 3D HTML visualizations using Plotly.
These are saved to the dashboard directory so they can be viewed in the UI.
"""

from __future__ import annotations
import json
import os
from pathlib import Path

from smolagents import tool

_VISUALIZER_DIR = Path(__file__).parent.parent.parent / "dashboard" / "static" / "holograms"

@tool
def generate_3d_scatter_plot(data_json: str, title: str = "3D Holographic Projection") -> str:
    """
    Generate an interactive 3D scatter plot (hologram) from JSON data.
    The plot is saved as an HTML file that the user can view and rotate.

    Args:
        data_json: JSON string containing a list of dictionaries with 'x', 'y', 'z', and optional 'label'.
                   Example: '[{"x":1,"y":2,"z":3,"label":"Point A"}]'
        title: The title of the 3D visualization.

    Returns:
        The URL path to view the 3D hologram.
    """
    try:
        import plotly.graph_objects as go
        
        data = json.loads(data_json)
        if not data:
            return "Error: Empty data provided."
            
        x_vals = [d.get("x", 0) for d in data]
        y_vals = [d.get("y", 0) for d in data]
        z_vals = [d.get("z", 0) for d in data]
        labels = [d.get("label", f"P{i}") for i, d in enumerate(data)]
        
        fig = go.Figure(data=[go.Scatter3d(
            x=x_vals,
            y=y_vals,
            z=z_vals,
            mode='markers+text',
            text=labels,
            marker=dict(
                size=8,
                color=z_vals,                # set color to an array/list of desired values
                colorscale='Viridis',       # choose a colorscale
                opacity=0.8
            )
        )])
        
        # Style like FRIDAY HUD
        fig.update_layout(
            title=title,
            template="plotly_dark",
            paper_bgcolor='rgba(0,0,0,0)',
            plot_bgcolor='rgba(0,0,0,0)',
            scene=dict(
                xaxis=dict(showbackground=False, gridcolor='#00f0ff33', color='#00f0ff'),
                yaxis=dict(showbackground=False, gridcolor='#00f0ff33', color='#00f0ff'),
                zaxis=dict(showbackground=False, gridcolor='#00f0ff33', color='#00f0ff'),
            ),
            margin=dict(l=0, r=0, b=0, t=40)
        )
        
        _VISUALIZER_DIR.mkdir(parents=True, exist_ok=True)
        filename = f"holo_{abs(hash(title))}.html"
        filepath = _VISUALIZER_DIR / filename
        
        # Save as standalone HTML
        fig.write_html(str(filepath), include_plotlyjs="cdn")
        
        return f"3D Hologram Generated Successfully! Tell the user they can view it at: /static/holograms/{filename}"
        
    except ImportError:
        return "Error: plotly not installed. Run: pip install plotly"
    except Exception as e:
        return f"3D Visualization error: {e}"
