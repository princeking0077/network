"""Protein-protein interaction network builder."""

from typing import Dict, List, Optional, Any, Tuple
import networkx as nx
from api_clients import STRINGClient, UniProtClient
from database import DatabaseManager
from utils.logger import get_logger

logger = get_logger(__name__)


class PPINetworkBuilder:
    """Build and analyze protein-protein interaction networks."""

    def __init__(self, db_manager: Optional[DatabaseManager] = None):
        """
        Initialize PPI network builder.

        Args:
            db_manager: Database manager instance
        """
        self.db_manager = db_manager or DatabaseManager()
        self.string = STRINGClient()
        self.uniprot = UniProtClient()

    def build_network(
        self,
        gene_symbols: List[str],
        species: int = 9606,
        confidence_score: float = 0.4,
        max_additional_nodes: int = 50,
        remove_disconnected: bool = True,
    ) -> nx.Graph:
        """
        Build PPI network for a list of genes.

        Args:
            gene_symbols: List of gene symbols
            species: NCBI Taxonomy ID
            confidence_score: Minimum STRING confidence score (0-1)
            max_additional_nodes: Maximum additional interactors to include
            remove_disconnected: Remove disconnected nodes

        Returns:
            NetworkX graph
        """
        logger.info(f"Building PPI network for {len(gene_symbols)} genes...")

        # Create network graph
        G = nx.Graph()

        # Add initial nodes
        for gene in gene_symbols:
            G.add_node(gene, type="target", color="#FF6B6B")

        # Get interactions from STRING
        interactions = self._get_string_interactions(
            gene_symbols, species, confidence_score
        )

        logger.info(f"Found {len(interactions)} interactions")

        # Add edges to graph
        for interaction in interactions:
            protein1 = interaction.get("preferredName_A") or interaction.get("ncbiTaxonId_A")
            protein2 = interaction.get("preferredName_B") or interaction.get("ncbiTaxonId_B")

            if protein1 and protein2:
                # Normalize gene symbols
                protein1 = protein1.upper().split(".")[1] if "." in protein1 else protein1.upper()
                protein2 = protein2.upper().split(".")[1] if "." in protein2 else protein2.upper()

                # Add nodes if not present
                if protein1 not in G:
                    G.add_node(protein1, type="interactor", color="#4ECDC4")
                if protein2 not in G:
                    G.add_node(protein2, type="interactor", color="#4ECDC4")

                # Add edge with weight
                score = interaction.get("score", 0) / 1000.0  # Normalize to 0-1
                G.add_edge(
                    protein1,
                    protein2,
                    weight=score,
                    combined_score=interaction.get("score", 0),
                )

        # Limit number of interactor nodes
        target_nodes = set(gene_symbols)
        interactor_nodes = [n for n in G.nodes() if n not in target_nodes]

        if len(interactor_nodes) > max_additional_nodes:
            # Keep interactors with most connections to target nodes
            interactor_scores = {}
            for node in interactor_nodes:
                connections_to_targets = sum(
                    1 for neighbor in G.neighbors(node) if neighbor in target_nodes
                )
                interactor_scores[node] = connections_to_targets

            # Sort and keep top nodes
            top_interactors = sorted(
                interactor_scores.items(), key=lambda x: x[1], reverse=True
            )[:max_additional_nodes]

            # Remove low-scoring interactors
            nodes_to_remove = set(interactor_nodes) - {n for n, _ in top_interactors}
            G.remove_nodes_from(nodes_to_remove)

        # Remove disconnected nodes
        if remove_disconnected:
            disconnected = list(nx.isolates(G))
            G.remove_nodes_from(disconnected)
            logger.info(f"Removed {len(disconnected)} disconnected nodes")

        logger.info(f"Network built: {G.number_of_nodes()} nodes, {G.number_of_edges()} edges")

        # Store in database
        self._store_network(G, species)

        return G

    def _get_string_interactions(
        self, gene_symbols: List[str], species: int, confidence_score: float
    ) -> List[Dict[str, Any]]:
        """Get interactions from STRING database."""
        try:
            # Convert confidence score (0-1) to STRING score (0-1000)
            required_score = int(confidence_score * 1000)

            # Get network from STRING
            interactions = self.string.get_network(
                identifiers=gene_symbols,
                species=species,
                required_score=required_score,
                limit=1000,
            )

            return interactions
        except Exception as e:
            logger.error(f"Failed to get STRING interactions: {e}")
            return []

    def _store_network(self, G: nx.Graph, species: int):
        """Store network in database."""
        try:
            # Store proteins
            protein_map = {}
            for node in G.nodes():
                protein = self.db_manager.add_protein(
                    uniprot_id=node,  # This should be mapped to actual UniProt ID
                    gene_symbol=node,
                    organism="Homo sapiens" if species == 9606 else f"Species_{species}",
                    organism_id=species,
                    source="STRING",
                )
                protein_map[node] = protein.id

            # Store interactions
            for edge in G.edges(data=True):
                protein1, protein2, data = edge
                if protein1 in protein_map and protein2 in protein_map:
                    self.db_manager.add_protein_interaction(
                        protein1_id=protein_map[protein1],
                        protein2_id=protein_map[protein2],
                        confidence_score=data.get("weight", 0),
                        combined_score=data.get("combined_score", 0),
                        source="STRING",
                    )

            logger.info("Network stored in database")
        except Exception as e:
            logger.error(f"Failed to store network: {e}")

    def get_network_stats(self, G: nx.Graph) -> Dict[str, Any]:
        """
        Calculate network statistics.

        Args:
            G: NetworkX graph

        Returns:
            Dictionary of network statistics
        """
        stats = {
            "num_nodes": G.number_of_nodes(),
            "num_edges": G.number_of_edges(),
            "density": nx.density(G),
            "avg_degree": sum(dict(G.degree()).values()) / G.number_of_nodes() if G.number_of_nodes() > 0 else 0,
        }

        # Add clustering coefficient if graph is not empty
        if G.number_of_nodes() > 0:
            stats["avg_clustering"] = nx.average_clustering(G)

        # Find connected components
        if G.number_of_nodes() > 0:
            components = list(nx.connected_components(G))
            stats["num_components"] = len(components)
            stats["largest_component_size"] = len(max(components, key=len)) if components else 0

        # Calculate centrality for top nodes
        if G.number_of_nodes() > 0:
            degree_centrality = nx.degree_centrality(G)
            top_nodes = sorted(degree_centrality.items(), key=lambda x: x[1], reverse=True)[:10]
            stats["top_hub_nodes"] = [{"node": node, "centrality": cent} for node, cent in top_nodes]

        return stats

    def get_subnetwork(
        self, G: nx.Graph, nodes: List[str], expand: bool = True
    ) -> nx.Graph:
        """
        Extract subnetwork around specific nodes.

        Args:
            G: Full network graph
            nodes: List of nodes to include
            expand: Include immediate neighbors

        Returns:
            Subnetwork graph
        """
        if expand:
            # Include nodes and their neighbors
            expanded_nodes = set(nodes)
            for node in nodes:
                if node in G:
                    expanded_nodes.update(G.neighbors(node))
            return G.subgraph(expanded_nodes).copy()
        else:
            # Only include specified nodes
            return G.subgraph(nodes).copy()

    def find_shortest_path(
        self, G: nx.Graph, source: str, target: str
    ) -> Optional[List[str]]:
        """
        Find shortest path between two nodes.

        Args:
            G: Network graph
            source: Source node
            target: Target node

        Returns:
            List of nodes in shortest path or None
        """
        try:
            if source in G and target in G:
                return nx.shortest_path(G, source, target)
        except nx.NetworkXNoPath:
            logger.warning(f"No path found between {source} and {target}")
        return None

    def identify_modules(
        self, G: nx.Graph, algorithm: str = "louvain"
    ) -> Dict[str, int]:
        """
        Identify network modules/communities.

        Args:
            G: Network graph
            algorithm: Community detection algorithm

        Returns:
            Dictionary mapping nodes to community IDs
        """
        try:
            if algorithm == "louvain":
                import community as community_louvain
                return community_louvain.best_partition(G)
            else:
                # Use greedy modularity communities
                communities = nx.community.greedy_modularity_communities(G)
                node_to_community = {}
                for idx, community in enumerate(communities):
                    for node in community:
                        node_to_community[node] = idx
                return node_to_community
        except Exception as e:
            logger.error(f"Failed to identify modules: {e}")
            return {}
