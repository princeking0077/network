"""STRING database API client."""

from typing import Dict, List, Optional, Any
from .base_client import BaseAPIClient
from utils.logger import get_logger

logger = get_logger(__name__)


class STRINGClient(BaseAPIClient):
    """Client for STRING database API."""

    def __init__(self, **kwargs):
        """Initialize STRING client."""
        super().__init__(
            base_url="https://string-db.org/api",
            rate_limit=0.5,
            **kwargs,
        )

    def get_network(
        self,
        identifiers: List[str],
        species: int = 9606,
        required_score: int = 400,
        network_type: str = "physical",
        limit: int = 500,
    ) -> List[Dict[str, Any]]:
        """
        Get protein-protein interaction network.

        Args:
            identifiers: List of protein identifiers (gene symbols, UniProt IDs)
            species: NCBI taxonomy ID (default: 9606 for human)
            required_score: Minimum required interaction score (0-1000)
            network_type: Type of network ('physical' or 'functional')
            limit: Maximum number of nodes

        Returns:
            List of interactions
        """
        try:
            endpoint = "/json/network"
            params = {
                "identifiers": "%0d".join(identifiers),
                "species": species,
                "required_score": required_score,
                "network_type": network_type,
                "limit": limit,
            }
            return self.get(endpoint, params=params)
        except Exception as e:
            logger.error(f"Failed to get network: {e}")
            return []

    def get_interactions(
        self,
        identifiers: List[str],
        species: int = 9606,
        required_score: int = 400,
    ) -> List[Dict[str, Any]]:
        """
        Get interactions for proteins.

        Args:
            identifiers: List of protein identifiers
            species: NCBI taxonomy ID
            required_score: Minimum required interaction score (0-1000)

        Returns:
            List of interactions
        """
        try:
            endpoint = "/json/interaction_partners"
            params = {
                "identifiers": "%0d".join(identifiers),
                "species": species,
                "required_score": required_score,
            }
            return self.get(endpoint, params=params)
        except Exception as e:
            logger.error(f"Failed to get interactions: {e}")
            return []

    def get_enrichment(
        self, identifiers: List[str], species: int = 9606
    ) -> Dict[str, Any]:
        """
        Get functional enrichment analysis.

        Args:
            identifiers: List of protein identifiers
            species: NCBI taxonomy ID

        Returns:
            Enrichment results (GO, KEGG, etc.)
        """
        try:
            endpoint = "/json/enrichment"
            params = {"identifiers": "%0d".join(identifiers), "species": species}
            return self.get(endpoint, params=params)
        except Exception as e:
            logger.error(f"Failed to get enrichment: {e}")
            return {}

    def get_ppi_enrichment(
        self, identifiers: List[str], species: int = 9606
    ) -> Optional[Dict[str, Any]]:
        """
        Get PPI enrichment p-value.

        Args:
            identifiers: List of protein identifiers
            species: NCBI taxonomy ID

        Returns:
            PPI enrichment data
        """
        try:
            endpoint = "/json/ppi_enrichment"
            params = {"identifiers": "%0d".join(identifiers), "species": species}
            return self.get(endpoint, params=params)
        except Exception as e:
            logger.error(f"Failed to get PPI enrichment: {e}")
            return None

    def map_identifiers(
        self, identifiers: List[str], species: int = 9606
    ) -> List[Dict[str, Any]]:
        """
        Map identifiers to STRING IDs.

        Args:
            identifiers: List of protein identifiers
            species: NCBI taxonomy ID

        Returns:
            List of mapped identifiers
        """
        try:
            endpoint = "/json/get_string_ids"
            params = {"identifiers": "%0d".join(identifiers), "species": species}
            return self.get(endpoint, params=params)
        except Exception as e:
            logger.error(f"Failed to map identifiers: {e}")
            return []

    def get_protein_info(
        self, string_ids: List[str]
    ) -> List[Dict[str, Any]]:
        """
        Get protein information.

        Args:
            string_ids: List of STRING protein IDs

        Returns:
            List of protein information
        """
        try:
            endpoint = "/json/get_protein_info"
            params = {"identifiers": "%0d".join(string_ids)}
            return self.get(endpoint, params=params)
        except Exception as e:
            logger.error(f"Failed to get protein info: {e}")
            return []

    def get_homology(
        self,
        identifiers: List[str],
        source_species: int = 9606,
        target_species: int = 10090,
    ) -> List[Dict[str, Any]]:
        """
        Get homologs across species.

        Args:
            identifiers: List of protein identifiers
            source_species: Source species NCBI taxonomy ID
            target_species: Target species NCBI taxonomy ID

        Returns:
            List of homology mappings
        """
        try:
            endpoint = "/json/homology"
            params = {
                "identifiers": "%0d".join(identifiers),
                "species": source_species,
                "target_species": target_species,
            }
            return self.get(endpoint, params=params)
        except Exception as e:
            logger.error(f"Failed to get homology: {e}")
            return []
