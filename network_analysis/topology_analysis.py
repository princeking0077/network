"""Network topology analysis."""

import networkx as nx
from typing import Dict, List, Optional, Any
from utils.logger import get_logger

logger = get_logger(__name__)


class TopologyAnalyzer:
    """Analyze network topology and identify important nodes."""

    @staticmethod
    def calculate_centralities(G: nx.Graph) -> Dict[str, Dict[str, float]]:
        """
        Calculate multiple centrality measures.

        Args:
            G: Network graph

        Returns:
            Dictionary mapping nodes to centrality scores
        """
        if G.number_of_nodes() == 0:
            return {}

        centralities = {}

        # Degree centrality
        degree_cent = nx.degree_centrality(G)

        # Betweenness centrality
        try:
            betweenness_cent = nx.betweenness_centrality(G)
        except:
            betweenness_cent = {node: 0 for node in G.nodes()}

        # Closeness centrality
        try:
            closeness_cent = nx.closeness_centrality(G)
        except:
            closeness_cent = {node: 0 for node in G.nodes()}

        # Eigenvector centrality
        try:
            eigenvector_cent = nx.eigenvector_centrality(G, max_iter=1000)
        except:
            eigenvector_cent = {node: 0 for node in G.nodes()}

        # Combine all centralities
        for node in G.nodes():
            centralities[node] = {
                "degree": degree_cent.get(node, 0),
                "betweenness": betweenness_cent.get(node, 0),
                "closeness": closeness_cent.get(node, 0),
                "eigenvector": eigenvector_cent.get(node, 0),
            }

        return centralities

    @staticmethod
    def identify_hubs(
        G: nx.Graph, method: str = "degree", top_n: int = 10
    ) -> List[Tuple[str, float]]:
        """
        Identify hub nodes.

        Args:
            G: Network graph
            method: Method to use (degree, betweenness, etc.)
            top_n: Number of top hubs to return

        Returns:
            List of (node, score) tuples
        """
        if method == "degree":
            scores = nx.degree_centrality(G)
        elif method == "betweenness":
            scores = nx.betweenness_centrality(G)
        elif method == "closeness":
            scores = nx.closeness_centrality(G)
        elif method == "eigenvector":
            try:
                scores = nx.eigenvector_centrality(G, max_iter=1000)
            except:
                scores = nx.degree_centrality(G)
        else:
            scores = nx.degree_centrality(G)

        sorted_nodes = sorted(scores.items(), key=lambda x: x[1], reverse=True)
        return sorted_nodes[:top_n]

    @staticmethod
    def calculate_clustering_coefficient(G: nx.Graph) -> Dict[str, float]:
        """
        Calculate clustering coefficient for each node.

        Args:
            G: Network graph

        Returns:
            Dictionary mapping nodes to clustering coefficients
        """
        return nx.clustering(G)

    @staticmethod
    def find_bridges(G: nx.Graph) -> List[Tuple[str, str]]:
        """
        Find bridge edges in the network.

        Args:
            G: Network graph

        Returns:
            List of bridge edges
        """
        return list(nx.bridges(G))

    @staticmethod
    def calculate_network_diameter(G: nx.Graph) -> Optional[int]:
        """
        Calculate network diameter.

        Args:
            G: Network graph

        Returns:
            Diameter or None if graph is not connected
        """
        try:
            if nx.is_connected(G):
                return nx.diameter(G)
            else:
                # Return diameter of largest component
                largest_cc = max(nx.connected_components(G), key=len)
                subgraph = G.subgraph(largest_cc)
                return nx.diameter(subgraph)
        except:
            return None

    @staticmethod
    def calculate_average_path_length(G: nx.Graph) -> Optional[float]:
        """
        Calculate average shortest path length.

        Args:
            G: Network graph

        Returns:
            Average path length or None
        """
        try:
            if nx.is_connected(G):
                return nx.average_shortest_path_length(G)
            else:
                # Calculate for largest component
                largest_cc = max(nx.connected_components(G), key=len)
                subgraph = G.subgraph(largest_cc)
                return nx.average_shortest_path_length(subgraph)
        except:
            return None
