"""Network clustering and community detection."""

import networkx as nx
from typing import Dict, List, Set, Optional
from utils.logger import get_logger

logger = get_logger(__name__)


class NetworkClustering:
    """Detect communities and clusters in networks."""

    @staticmethod
    def detect_communities_greedy(G: nx.Graph) -> List[Set[str]]:
        """
        Detect communities using greedy modularity optimization.

        Args:
            G: Network graph

        Returns:
            List of communities (sets of nodes)
        """
        try:
            communities = nx.community.greedy_modularity_communities(G)
            return [set(c) for c in communities]
        except Exception as e:
            logger.error(f"Community detection failed: {e}")
            return []

    @staticmethod
    def detect_communities_label_propagation(G: nx.Graph) -> List[Set[str]]:
        """
        Detect communities using label propagation.

        Args:
            G: Network graph

        Returns:
            List of communities
        """
        try:
            communities = nx.community.label_propagation_communities(G)
            return [set(c) for c in communities]
        except Exception as e:
            logger.error(f"Label propagation failed: {e}")
            return []

    @staticmethod
    def assign_community_ids(
        G: nx.Graph, communities: List[Set[str]]
    ) -> Dict[str, int]:
        """
        Assign community IDs to nodes.

        Args:
            G: Network graph
            communities: List of communities

        Returns:
            Dictionary mapping nodes to community IDs
        """
        node_to_community = {}
        for idx, community in enumerate(communities):
            for node in community:
                node_to_community[node] = idx

        return node_to_community

    @staticmethod
    def calculate_modularity(
        G: nx.Graph, communities: List[Set[str]]
    ) -> float:
        """
        Calculate modularity of a community partition.

        Args:
            G: Network graph
            communities: List of communities

        Returns:
            Modularity score
        """
        try:
            return nx.community.modularity(G, communities)
        except:
            return 0.0

    @staticmethod
    def find_k_cliques(G: nx.Graph, k: int = 3) -> List[Set[str]]:
        """
        Find k-clique communities.

        Args:
            G: Network graph
            k: Clique size

        Returns:
            List of k-clique communities
        """
        try:
            communities = list(nx.community.k_clique_communities(G, k))
            return [set(c) for c in communities]
        except Exception as e:
            logger.error(f"K-clique detection failed: {e}")
            return []
