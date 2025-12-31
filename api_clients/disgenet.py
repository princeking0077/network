"""DisGeNET API client."""

from typing import Dict, List, Optional, Any
from .base_client import BaseAPIClient
from utils.logger import get_logger

logger = get_logger(__name__)


class DisGeNETClient(BaseAPIClient):
    """Client for DisGeNET REST API."""

    def __init__(self, api_key: Optional[str] = None, **kwargs):
        """
        Initialize DisGeNET client.

        Args:
            api_key: DisGeNET API key (required for full access)
        """
        super().__init__(
            base_url="https://www.disgenet.org/api",
            api_key=api_key,
            rate_limit=1.0,
            **kwargs,
        )

        if api_key:
            self.session.headers.update({"Authorization": f"Bearer {api_key}"})

    def get_disease_genes(
        self,
        disease_id: str,
        source: str = "ALL",
        score_min: float = 0.0,
        limit: int = 100,
    ) -> List[Dict[str, Any]]:
        """
        Get genes associated with a disease.

        Args:
            disease_id: Disease ID (UMLS CUI, MeSH, OMIM, etc.)
            source: Data source (ALL, CURATED, LITERATURE, etc.)
            score_min: Minimum DisGeNET score
            limit: Maximum number of results

        Returns:
            List of gene-disease associations
        """
        try:
            endpoint = "/gda/disease"
            params = {
                "disease": disease_id,
                "source": source,
                "min_score": score_min,
                "limit": limit,
                "format": "json",
            }
            result = self.get(endpoint, params=params)
            return result if isinstance(result, list) else []
        except Exception as e:
            logger.error(f"Failed to get genes for disease {disease_id}: {e}")
            return []

    def get_gene_diseases(
        self,
        gene_symbol: str,
        source: str = "ALL",
        score_min: float = 0.0,
        limit: int = 100,
    ) -> List[Dict[str, Any]]:
        """
        Get diseases associated with a gene.

        Args:
            gene_symbol: Gene symbol (e.g., 'TP53')
            source: Data source
            score_min: Minimum DisGeNET score
            limit: Maximum number of results

        Returns:
            List of gene-disease associations
        """
        try:
            endpoint = "/gda/gene"
            params = {
                "gene": gene_symbol,
                "source": source,
                "min_score": score_min,
                "limit": limit,
                "format": "json",
            }
            result = self.get(endpoint, params=params)
            return result if isinstance(result, list) else []
        except Exception as e:
            logger.error(f"Failed to get diseases for gene {gene_symbol}: {e}")
            return []

    def search_disease(
        self, query: str, limit: int = 10
    ) -> List[Dict[str, Any]]:
        """
        Search diseases by name.

        Args:
            query: Search query
            limit: Maximum number of results

        Returns:
            List of diseases
        """
        try:
            endpoint = "/disease/search"
            params = {"q": query, "limit": limit, "format": "json"}
            result = self.get(endpoint, params=params)
            return result if isinstance(result, list) else []
        except Exception as e:
            logger.error(f"Failed to search diseases for {query}: {e}")
            return []

    def get_disease_info(self, disease_id: str) -> Optional[Dict[str, Any]]:
        """
        Get detailed disease information.

        Args:
            disease_id: Disease ID

        Returns:
            Disease information or None
        """
        try:
            endpoint = f"/disease/{disease_id}"
            params = {"format": "json"}
            return self.get(endpoint, params=params)
        except Exception as e:
            logger.error(f"Failed to get disease info for {disease_id}: {e}")
            return None

    def get_variant_gene_associations(
        self, gene_symbol: str, limit: int = 100
    ) -> List[Dict[str, Any]]:
        """
        Get variant-gene-disease associations.

        Args:
            gene_symbol: Gene symbol
            limit: Maximum number of results

        Returns:
            List of variant associations
        """
        try:
            endpoint = "/vda/gene"
            params = {"gene": gene_symbol, "limit": limit, "format": "json"}
            result = self.get(endpoint, params=params)
            return result if isinstance(result, list) else []
        except Exception as e:
            logger.error(f"Failed to get variants for gene {gene_symbol}: {e}")
            return []

    def get_top_diseases(
        self, gene_symbols: List[str], limit: int = 20
    ) -> List[Dict[str, Any]]:
        """
        Get top diseases for a set of genes.

        Args:
            gene_symbols: List of gene symbols
            limit: Maximum number of results

        Returns:
            List of diseases ranked by relevance
        """
        try:
            # Get diseases for each gene
            all_diseases = {}
            for gene in gene_symbols:
                diseases = self.get_gene_diseases(gene, limit=limit)
                for disease in diseases:
                    disease_id = disease.get("disease_id")
                    score = disease.get("score", 0)

                    if disease_id in all_diseases:
                        all_diseases[disease_id]["score"] += score
                        all_diseases[disease_id]["gene_count"] += 1
                    else:
                        disease["gene_count"] = 1
                        all_diseases[disease_id] = disease

            # Sort by combined score
            sorted_diseases = sorted(
                all_diseases.values(),
                key=lambda x: (x.get("gene_count", 0), x.get("score", 0)),
                reverse=True,
            )

            return sorted_diseases[:limit]
        except Exception as e:
            logger.error(f"Failed to get top diseases: {e}")
            return []
