"""General chart generation utilities."""

from typing import Dict, List, Optional, Any

try:
    import matplotlib.pyplot as plt
    import seaborn as sns
    MATPLOTLIB_AVAILABLE = True
except ImportError:
    MATPLOTLIB_AVAILABLE = False

try:
    import plotly.graph_objects as go
    import plotly.express as px
    PLOTLY_AVAILABLE = True
except ImportError:
    PLOTLY_AVAILABLE = False

from utils.logger import get_logger

logger = get_logger(__name__)


class ChartGenerator:
    """Generate various charts for analysis results."""

    @staticmethod
    def create_target_distribution(
        targets: List[Dict[str, Any]], output_file: Optional[str] = None
    ) -> Optional[str]:
        """
        Create distribution chart of target confidence scores.

        Args:
            targets: List of target dictionaries
            output_file: Output file path

        Returns:
            Path to saved file or None
        """
        if not MATPLOTLIB_AVAILABLE:
            return None

        try:
            confidence_scores = [t.get("confidence_score", 0) for t in targets]

            plt.figure(figsize=(10, 6))
            plt.hist(confidence_scores, bins=20, edgecolor="black", alpha=0.7)
            plt.xlabel("Confidence Score")
            plt.ylabel("Number of Targets")
            plt.title("Distribution of Target Prediction Confidence Scores")
            plt.grid(True, alpha=0.3)

            if output_file:
                plt.savefig(output_file, dpi=300, bbox_inches="tight")
                logger.info(f"Chart saved to {output_file}")
                plt.close()
                return output_file
            else:
                plt.show()
                return None

        except Exception as e:
            logger.error(f"Failed to create distribution chart: {e}")
            return None

    @staticmethod
    def create_network_degree_distribution(
        degrees: List[int], output_file: Optional[str] = None
    ) -> Optional[str]:
        """
        Create degree distribution plot.

        Args:
            degrees: List of node degrees
            output_file: Output file path

        Returns:
            Path to saved file or None
        """
        if not MATPLOTLIB_AVAILABLE:
            return None

        try:
            plt.figure(figsize=(10, 6))
            plt.hist(degrees, bins=30, edgecolor="black", alpha=0.7)
            plt.xlabel("Node Degree")
            plt.ylabel("Frequency")
            plt.title("Network Degree Distribution")
            plt.grid(True, alpha=0.3)

            if output_file:
                plt.savefig(output_file, dpi=300, bbox_inches="tight")
                plt.close()
                return output_file
            else:
                plt.show()
                return None

        except Exception as e:
            logger.error(f"Failed to create degree distribution: {e}")
            return None

    @staticmethod
    def create_summary_statistics(stats: Dict[str, Any]) -> Optional[Any]:
        """
        Create summary statistics visualization.

        Args:
            stats: Dictionary of statistics

        Returns:
            Plotly figure or None
        """
        if not PLOTLY_AVAILABLE:
            return None

        try:
            labels = list(stats.keys())
            values = list(stats.values())

            fig = go.Figure(
                data=[
                    go.Bar(
                        x=labels,
                        y=values,
                        marker_color="indianred",
                    )
                ]
            )

            fig.update_layout(
                title="Analysis Summary Statistics",
                xaxis_title="Metric",
                yaxis_title="Value",
                showlegend=False,
            )

            return fig

        except Exception as e:
            logger.error(f"Failed to create summary statistics: {e}")
            return None
