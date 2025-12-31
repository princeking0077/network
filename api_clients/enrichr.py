"""Enrichr API client."""

from typing import Dict, List, Optional, Any
from .base_client import BaseAPIClient
from utils.logger import get_logger

logger = get_logger(__name__)


class EnrichrClient(BaseAPIClient):
    """Client for Enrichr API."""

    def __init__(self, **kwargs):
        """Initialize Enrichr client."""
        super().__init__(
            base_url="https://maayanlab.cloud/Enrichr",
            rate_limit=0.5,
            **kwargs,
        )

    def add_gene_list(
        self, gene_list: List[str], description: str = "NetworkPharmacology"
    ) -> Optional[Dict[str, Any]]:
        """
        Submit a gene list to Enrichr.

        Args:
            gene_list: List of gene symbols
            description: Description of the gene list

        Returns:
            Response with list ID or None
        """
        try:
            endpoint = "/addList"
            genes_str = "\n".join(gene_list)
            data = {"list": genes_str, "description": description}

            response = self.post(endpoint, data=data)
            return response
        except Exception as e:
            logger.error(f"Failed to add gene list: {e}")
            return None

    def get_enrichment(
        self, user_list_id: int, gene_set_library: str = "KEGG_2021_Human"
    ) -> List[Dict[str, Any]]:
        """
        Get enrichment results for a gene list.

        Args:
            user_list_id: User list ID from add_gene_list
            gene_set_library: Gene set library to use for enrichment

        Returns:
            List of enrichment results
        """
        try:
            endpoint = f"/enrich"
            params = {
                "userListId": user_list_id,
                "backgroundType": gene_set_library,
            }
            result = self.get(endpoint, params=params)

            # Parse results
            enrichment_results = []
            if isinstance(result, dict) and gene_set_library in result:
                for entry in result[gene_set_library]:
                    if len(entry) >= 9:
                        enrichment_results.append({
                            "rank": entry[0],
                            "term": entry[1],
                            "p_value": entry[2],
                            "z_score": entry[3],
                            "combined_score": entry[4],
                            "overlapping_genes": entry[5],
                            "adjusted_p_value": entry[6],
                            "old_p_value": entry[7],
                            "old_adjusted_p_value": entry[8],
                        })

            return enrichment_results
        except Exception as e:
            logger.error(f"Failed to get enrichment: {e}")
            return []

    def get_libraries(self) -> List[str]:
        """
        Get available gene set libraries.

        Returns:
            List of library names
        """
        try:
            endpoint = "/datasetStatistics"
            result = self.get(endpoint)

            if isinstance(result, dict) and "statistics" in result:
                return list(result["statistics"].keys())

            return []
        except Exception as e:
            logger.error(f"Failed to get libraries: {e}")
            return []

    def enrich_multiple_libraries(
        self, gene_list: List[str], libraries: Optional[List[str]] = None
    ) -> Dict[str, List[Dict[str, Any]]]:
        """
        Perform enrichment analysis across multiple libraries.

        Args:
            gene_list: List of gene symbols
            libraries: List of libraries to use (None for default set)

        Returns:
            Dictionary mapping library names to enrichment results
        """
        if libraries is None:
            libraries = [
                "KEGG_2021_Human",
                "GO_Biological_Process_2021",
                "GO_Molecular_Function_2021",
                "GO_Cellular_Component_2021",
                "Reactome_2022",
                "WikiPathways_2021_Human",
            ]

        # Add gene list
        response = self.add_gene_list(gene_list)
        if not response or "userListId" not in response:
            logger.error("Failed to add gene list")
            return {}

        user_list_id = response["userListId"]

        # Get enrichment for each library
        results = {}
        for library in libraries:
            enrichment = self.get_enrichment(user_list_id, library)
            if enrichment:
                results[library] = enrichment

        return results

    def export_results(
        self,
        user_list_id: int,
        gene_set_library: str,
        file_format: str = "json",
    ) -> Optional[str]:
        """
        Export enrichment results.

        Args:
            user_list_id: User list ID
            gene_set_library: Gene set library
            file_format: Export format (json, txt, csv)

        Returns:
            Export data or None
        """
        try:
            endpoint = f"/export"
            params = {
                "userListId": user_list_id,
                "backgroundType": gene_set_library,
                "filename": f"enrichment.{file_format}",
            }

            if file_format == "json":
                return self.get(endpoint, params=params)
            else:
                response = self.session.get(
                    self._build_url(endpoint),
                    params=params,
                    timeout=self.timeout,
                )
                response.raise_for_status()
                return response.text

        except Exception as e:
            logger.error(f"Failed to export results: {e}")
            return None
