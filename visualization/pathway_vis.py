"""Pathway visualization."""

from typing import Dict, List, Optional, Any

try:
    import plotly.graph_objects as go
    import plotly.express as px
    PLOTLY_AVAILABLE = True
except ImportError:
    PLOTLY_AVAILABLE = False

from utils.logger import get_logger

logger = get_logger(__name__)


class PathwayVisualizer:
    """Visualize pathway enrichment results."""

    @staticmethod
    def create_enrichment_bar_chart(
        pathways: List[Dict[str, Any]],
        top_n: int = 20,
        value_key: str = "p_value",
        title: str = "Top Enriched Pathways",
    ) -> Optional[Any]:
        """
        Create bar chart of enriched pathways.

        Args:
            pathways: List of pathway dictionaries
            top_n: Number of top pathways to show
            value_key: Key to use for values (p_value, combined_score, etc.)
            title: Chart title

        Returns:
            Plotly figure or None
        """
        if not PLOTLY_AVAILABLE:
            logger.error("Plotly not available")
            return None

        try:
            # Sort and limit pathways
            if value_key == "p_value":
                sorted_pathways = sorted(pathways, key=lambda x: x.get(value_key, 1))
            else:
                sorted_pathways = sorted(
                    pathways, key=lambda x: x.get(value_key, 0), reverse=True
                )

            top_pathways = sorted_pathways[:top_n]

            # Prepare data
            names = [p.get("pathway_name", "Unknown")[:50] for p in top_pathways]
            values = [p.get(value_key, 0) for p in top_pathways]

            # Create bar chart
            fig = go.Figure(
                data=[
                    go.Bar(
                        y=names[::-1],  # Reverse for better display
                        x=values[::-1],
                        orientation="h",
                        marker=dict(
                            color=values[::-1],
                            colorscale="Blues" if value_key == "p_value" else "Reds",
                            showscale=True,
                        ),
                    )
                ]
            )

            x_title = "-log10(p-value)" if value_key == "p_value" else value_key
            if value_key == "p_value":
                # Convert to -log10 scale
                import math
                fig.data[0].x = [-math.log10(v) if v > 0 else 0 for v in fig.data[0].x]

            fig.update_layout(
                title=title,
                xaxis_title=x_title,
                yaxis_title="Pathway",
                height=max(400, top_n * 25),
                margin=dict(l=300),
            )

            return fig

        except Exception as e:
            logger.error(f"Failed to create bar chart: {e}")
            return None

    @staticmethod
    def create_pathway_comparison(
        pathway_results: Dict[str, List[Dict[str, Any]]],
        top_n: int = 10,
    ) -> Optional[Any]:
        """
        Create comparison of pathways across databases.

        Args:
            pathway_results: Dictionary mapping database names to pathway lists
            top_n: Number of top pathways per database

        Returns:
            Plotly figure or None
        """
        if not PLOTLY_AVAILABLE:
            return None

        try:
            data = []

            for database, pathways in pathway_results.items():
                # Get top pathways
                sorted_pathways = sorted(
                    pathways, key=lambda x: x.get("p_value", 1)
                )[:top_n]

                for pathway in sorted_pathways:
                    data.append({
                        "Database": database,
                        "Pathway": pathway.get("pathway_name", "Unknown")[:40],
                        "P-value": pathway.get("p_value", 1),
                        "Gene Count": pathway.get("num_genes", 0),
                    })

            if not data:
                return None

            import pandas as pd
            df = pd.DataFrame(data)

            # Create grouped bar chart
            fig = px.bar(
                df,
                x="Pathway",
                y="Gene Count",
                color="Database",
                barmode="group",
                title="Pathway Enrichment Comparison",
                hover_data=["P-value"],
            )

            fig.update_layout(
                xaxis_tickangle=-45,
                height=600,
            )

            return fig

        except Exception as e:
            logger.error(f"Failed to create comparison chart: {e}")
            return None

    @staticmethod
    def create_gene_pathway_heatmap(
        genes: List[str],
        pathways: List[Dict[str, Any]],
        top_pathways: int = 20,
    ) -> Optional[Any]:
        """
        Create heatmap showing gene-pathway relationships.

        Args:
            genes: List of genes
            pathways: List of pathways
            top_pathways: Number of pathways to include

        Returns:
            Plotly figure or None
        """
        if not PLOTLY_AVAILABLE:
            return None

        try:
            import pandas as pd
            import numpy as np

            # Sort pathways by significance
            sorted_pathways = sorted(
                pathways, key=lambda x: x.get("p_value", 1)
            )[:top_pathways]

            # Create binary matrix
            matrix = []
            pathway_names = []

            for pathway in sorted_pathways:
                pathway_name = pathway.get("pathway_name", "Unknown")[:40]
                pathway_names.append(pathway_name)

                pathway_genes = set(pathway.get("genes", []))
                row = [1 if gene in pathway_genes else 0 for gene in genes]
                matrix.append(row)

            # Create heatmap
            fig = go.Figure(
                data=go.Heatmap(
                    z=matrix,
                    x=genes,
                    y=pathway_names,
                    colorscale="Blues",
                    showscale=True,
                )
            )

            fig.update_layout(
                title="Gene-Pathway Association Heatmap",
                xaxis_title="Genes",
                yaxis_title="Pathways",
                height=max(400, len(pathway_names) * 20),
            )

            return fig

        except Exception as e:
            logger.error(f"Failed to create heatmap: {e}")
            return None
