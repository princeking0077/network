"""Reactome API client."""

from typing import Dict, List, Optional, Any
from .base_client import BaseAPIClient
from utils.logger import get_logger

logger = get_logger(__name__)


class ReactomeClient(BaseAPIClient):
    """Client for Reactome Content Service API."""

    def __init__(self, **kwargs):
        """Initialize Reactome client."""
        super().__init__(
            base_url="https://reactome.org/ContentService",
            rate_limit=0.5,
            **kwargs,
        )

    def get_pathway(self, pathway_id: str) -> Optional[Dict[str, Any]]:
        """
        Get pathway information.

        Args:
            pathway_id: Reactome pathway stable ID

        Returns:
            Pathway data or None
        """
        try:
            endpoint = f"/data/query/{pathway_id}"
            return self.get(endpoint)
        except Exception as e:
            logger.error(f"Failed to get pathway {pathway_id}: {e}")
            return None

    def search_pathways(
        self, query: str, species: str = "Homo sapiens", limit: int = 20
    ) -> List[Dict[str, Any]]:
        """
        Search pathways.

        Args:
            query: Search query
            species: Species name
            limit: Maximum number of results

        Returns:
            List of pathways
        """
        try:
            endpoint = "/search/query"
            params = {"query": query, "species": species, "types": "Pathway"}
            result = self.get(endpoint, params=params)
            entries = result.get("results", [])[:limit]
            return entries
        except Exception as e:
            logger.error(f"Failed to search pathways for {query}: {e}")
            return []

    def get_pathway_participants(self, pathway_id: str) -> List[Dict[str, Any]]:
        """
        Get participants (proteins, molecules) in a pathway.

        Args:
            pathway_id: Reactome pathway stable ID

        Returns:
            List of participants
        """
        try:
            endpoint = f"/data/participants/{pathway_id}"
            result = self.get(endpoint)
            return result if isinstance(result, list) else []
        except Exception as e:
            logger.error(f"Failed to get participants for {pathway_id}: {e}")
            return []

    def pathway_enrichment_analysis(
        self, gene_list: List[str], species: str = "Homo sapiens"
    ) -> Dict[str, Any]:
        """
        Perform pathway enrichment analysis.

        Args:
            gene_list: List of gene symbols or identifiers
            species: Species name

        Returns:
            Enrichment analysis results
        """
        try:
            endpoint = "/analysis/identifiers"
            params = {"species": species}
            data = "\n".join(gene_list)

            # Reactome expects plain text POST
            response = self.session.post(
                self._build_url(endpoint),
                params=params,
                data=data,
                headers={"Content-Type": "text/plain"},
                timeout=self.timeout,
            )
            response.raise_for_status()
            return response.json()
        except Exception as e:
            logger.error(f"Failed to perform enrichment analysis: {e}")
            return {}

    def get_enrichment_pathways(
        self, token: str, p_value: float = 0.05
    ) -> List[Dict[str, Any]]:
        """
        Get enriched pathways from analysis token.

        Args:
            token: Analysis token from pathway_enrichment_analysis
            p_value: Maximum p-value threshold

        Returns:
            List of enriched pathways
        """
        try:
            endpoint = f"/analysis/{token}/pathways"
            params = {"pValue": p_value, "includeDisease": False}
            result = self.get(endpoint, params=params)
            return result if isinstance(result, list) else []
        except Exception as e:
            logger.error(f"Failed to get enrichment pathways: {e}")
            return []

    def get_pathway_diagram(self, pathway_id: str) -> Optional[Dict[str, Any]]:
        """
        Get pathway diagram information.

        Args:
            pathway_id: Reactome pathway stable ID

        Returns:
            Diagram data or None
        """
        try:
            endpoint = f"/data/pathway/{pathway_id}/containedEvents"
            return self.get(endpoint)
        except Exception as e:
            logger.error(f"Failed to get diagram for {pathway_id}: {e}")
            return None

    def get_protein_pathways(
        self, uniprot_id: str, species: str = "Homo sapiens"
    ) -> List[Dict[str, Any]]:
        """
        Get pathways containing a protein.

        Args:
            uniprot_id: UniProt accession
            species: Species name

        Returns:
            List of pathways
        """
        try:
            endpoint = f"/data/pathways/low/entity/{uniprot_id}"
            params = {"species": species}
            result = self.get(endpoint, params=params)
            return result if isinstance(result, list) else []
        except Exception as e:
            logger.error(f"Failed to get pathways for {uniprot_id}: {e}")
            return []

    def get_interacting_molecules(
        self, identifier: str
    ) -> List[Dict[str, Any]]:
        """
        Get molecules that interact with the given identifier.

        Args:
            identifier: Gene symbol, UniProt ID, or other identifier

        Returns:
            List of interacting molecules
        """
        try:
            endpoint = f"/interactors/static/molecule/{identifier}"
            result = self.get(endpoint)
            return result.get("entities", []) if isinstance(result, dict) else []
        except Exception as e:
            logger.error(f"Failed to get interactors for {identifier}: {e}")
            return []
