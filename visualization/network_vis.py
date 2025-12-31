"""Network visualization using PyVis and Plotly."""

import networkx as nx
from typing import Dict, List, Optional, Any
import json

try:
    from pyvis.network import Network
    PYVIS_AVAILABLE = True
except ImportError:
    PYVIS_AVAILABLE = False

try:
    import plotly.graph_objects as go
    PLOTLY_AVAILABLE = True
except ImportError:
    PLOTLY_AVAILABLE = False

from utils.logger import get_logger

logger = get_logger(__name__)


class NetworkVisualizer:
    """Visualize protein-protein interaction networks."""

    @staticmethod
    def create_interactive_html(
        G: nx.Graph,
        output_file: str = "network.html",
        height: str = "750px",
        width: str = "100%",
    ) -> Optional[str]:
        """
        Create interactive HTML visualization using PyVis.

        Args:
            G: NetworkX graph
            output_file: Output HTML file path
            height: Height of visualization
            width: Width of visualization

        Returns:
            Path to HTML file or None
        """
        if not PYVIS_AVAILABLE:
            logger.error("PyVis not available. Install with: pip install pyvis")
            return None

        try:
            net = Network(height=height, width=width, notebook=False)

            # Add nodes with attributes
            for node in G.nodes():
                node_attrs = G.nodes[node]
                color = node_attrs.get("color", "#97C2FC")
                node_type = node_attrs.get("type", "unknown")
                title = f"{node} ({node_type})"

                net.add_node(
                    node,
                    label=node,
                    color=color,
                    title=title,
                    size=20,
                )

            # Add edges
            for edge in G.edges(data=True):
                source, target, data = edge
                weight = data.get("weight", 0.5)
                net.add_edge(source, target, value=weight * 5)

            # Configure physics
            net.set_options("""
            {
                "physics": {
                    "enabled": true,
                    "barnesHut": {
                        "gravitationalConstant": -8000,
                        "springLength": 150,
                        "springConstant": 0.04
                    },
                    "minVelocity": 0.75
                },
                "interaction": {
                    "hover": true,
                    "tooltipDelay": 100
                }
            }
            """)

            # Save
            net.save_graph(output_file)
            logger.info(f"Interactive network saved to {output_file}")

            return output_file

        except Exception as e:
            logger.error(f"Failed to create interactive visualization: {e}")
            return None

    @staticmethod
    def create_plotly_network(
        G: nx.Graph, layout: str = "spring"
    ) -> Optional[Any]:
        """
        Create network visualization using Plotly.

        Args:
            G: NetworkX graph
            layout: Layout algorithm (spring, circular, kamada_kawai)

        Returns:
            Plotly figure or None
        """
        if not PLOTLY_AVAILABLE:
            logger.error("Plotly not available")
            return None

        try:
            # Calculate layout
            if layout == "spring":
                pos = nx.spring_layout(G)
            elif layout == "circular":
                pos = nx.circular_layout(G)
            elif layout == "kamada_kawai":
                pos = nx.kamada_kawai_layout(G)
            else:
                pos = nx.spring_layout(G)

            # Create edge traces
            edge_trace = go.Scatter(
                x=[],
                y=[],
                line=dict(width=0.5, color="#888"),
                hoverinfo="none",
                mode="lines",
            )

            for edge in G.edges():
                x0, y0 = pos[edge[0]]
                x1, y1 = pos[edge[1]]
                edge_trace["x"] += tuple([x0, x1, None])
                edge_trace["y"] += tuple([y0, y1, None])

            # Create node traces
            node_trace = go.Scatter(
                x=[],
                y=[],
                text=[],
                mode="markers+text",
                hoverinfo="text",
                marker=dict(
                    showscale=True,
                    colorscale="YlGnBu",
                    size=10,
                    colorbar=dict(
                        thickness=15,
                        title="Node Connections",
                        xanchor="left",
                        titleside="right",
                    ),
                ),
                textposition="top center",
            )

            for node in G.nodes():
                x, y = pos[node]
                node_trace["x"] += tuple([x])
                node_trace["y"] += tuple([y])
                node_trace["text"] += tuple([node])

            # Color nodes by degree
            node_adjacencies = []
            for node in G.nodes():
                node_adjacencies.append(len(list(G.neighbors(node))))

            node_trace["marker"]["color"] = node_adjacencies

            # Create figure
            fig = go.Figure(
                data=[edge_trace, node_trace],
                layout=go.Layout(
                    title="Protein-Protein Interaction Network",
                    showlegend=False,
                    hovermode="closest",
                    margin=dict(b=0, l=0, r=0, t=40),
                    xaxis=dict(showgrid=False, zeroline=False, showticklabels=False),
                    yaxis=dict(showgrid=False, zeroline=False, showticklabels=False),
                ),
            )

            return fig

        except Exception as e:
            logger.error(f"Failed to create Plotly visualization: {e}")
            return None

    @staticmethod
    def export_to_cytoscape(G: nx.Graph, output_file: str = "network.json") -> Optional[str]:
        """
        Export network to Cytoscape JSON format.

        Args:
            G: NetworkX graph
            output_file: Output JSON file path

        Returns:
            Path to JSON file or None
        """
        try:
            cytoscape_data = {
                "elements": {
                    "nodes": [],
                    "edges": [],
                }
            }

            # Add nodes
            for node in G.nodes(data=True):
                cytoscape_data["elements"]["nodes"].append({
                    "data": {
                        "id": node[0],
                        "label": node[0],
                        **node[1],
                    }
                })

            # Add edges
            for edge in G.edges(data=True):
                cytoscape_data["elements"]["edges"].append({
                    "data": {
                        "source": edge[0],
                        "target": edge[1],
                        **edge[2],
                    }
                })

            # Save to file
            with open(output_file, "w") as f:
                json.dump(cytoscape_data, f, indent=2)

            logger.info(f"Cytoscape JSON saved to {output_file}")
            return output_file

        except Exception as e:
            logger.error(f"Failed to export to Cytoscape format: {e}")
            return None
