"""Enhanced network building utilities."""

import networkx as nx
from typing import Dict, List, Optional, Any, Tuple
from utils.logger import get_logger

logger = get_logger(__name__)


class EnhancedNetworkBuilder:
    """Advanced network building and manipulation."""

    @staticmethod
    def merge_networks(*networks: nx.Graph) -> nx.Graph:
        """
        Merge multiple networks.

        Args:
            *networks: Variable number of NetworkX graphs

        Returns:
            Merged network
        """
        merged = nx.Graph()

        for network in networks:
            merged = nx.compose(merged, network)

        return merged

    @staticmethod
    def add_node_attributes(
        G: nx.Graph, attributes: Dict[str, Dict[str, Any]]
    ) -> nx.Graph:
        """
        Add attributes to nodes.

        Args:
            G: Network graph
            attributes: Dictionary mapping node IDs to attribute dictionaries

        Returns:
            Graph with updated attributes
        """
        for node, attrs in attributes.items():
            if node in G:
                G.nodes[node].update(attrs)

        return G

    @staticmethod
    def filter_by_degree(
        G: nx.Graph, min_degree: Optional[int] = None, max_degree: Optional[int] = None
    ) -> nx.Graph:
        """
        Filter nodes by degree.

        Args:
            G: Network graph
            min_degree: Minimum degree
            max_degree: Maximum degree

        Returns:
            Filtered graph
        """
        nodes_to_keep = []
        for node, degree in G.degree():
            if min_degree is not None and degree < min_degree:
                continue
            if max_degree is not None and degree > max_degree:
                continue
            nodes_to_keep.append(node)

        return G.subgraph(nodes_to_keep).copy()

    @staticmethod
    def extract_largest_component(G: nx.Graph) -> nx.Graph:
        """
        Extract largest connected component.

        Args:
            G: Network graph

        Returns:
            Largest connected component
        """
        if G.number_of_nodes() == 0:
            return G

        largest_cc = max(nx.connected_components(G), key=len)
        return G.subgraph(largest_cc).copy()

    @staticmethod
    def create_bipartite_network(
        set1: List[str], set2: List[str], edges: List[Tuple[str, str]]
    ) -> nx.Graph:
        """
        Create a bipartite network.

        Args:
            set1: First set of nodes
            set2: Second set of nodes
            edges: List of edges between sets

        Returns:
            Bipartite graph
        """
        G = nx.Graph()

        # Add nodes with bipartite attribute
        G.add_nodes_from(set1, bipartite=0, color="#FF6B6B")
        G.add_nodes_from(set2, bipartite=1, color="#4ECDC4")

        # Add edges
        G.add_edges_from(edges)

        return G
