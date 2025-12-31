"""KEGG API client."""

from typing import Dict, List, Optional, Any
from .base_client import BaseAPIClient
from utils.logger import get_logger

logger = get_logger(__name__)


class KEGGClient(BaseAPIClient):
    """Client for KEGG REST API."""

    def __init__(self, **kwargs):
        """Initialize KEGG client."""
        super().__init__(
            base_url="https://rest.kegg.jp",
            rate_limit=1.0,  # Be respectful with KEGG
            **kwargs,
        )

    def _parse_kegg_response(self, text: str) -> Dict[str, str]:
        """Parse KEGG flat file format."""
        result = {}
        current_key = None
        current_value = []

        for line in text.split("\n"):
            if not line:
                continue

            if line[0] != " " and line[0] != "\t":
                # New key
                if current_key:
                    result[current_key] = "\n".join(current_value).strip()

                parts = line.split(None, 1)
                if len(parts) == 2:
                    current_key, value = parts
                    current_value = [value]
                else:
                    current_key = parts[0]
                    current_value = []
            else:
                # Continuation of previous key
                current_value.append(line.strip())

        # Add the last key
        if current_key:
            result[current_key] = "\n".join(current_value).strip()

        return result

    def get_pathway(self, pathway_id: str) -> Optional[Dict[str, Any]]:
        """
        Get pathway information.

        Args:
            pathway_id: KEGG pathway ID (e.g., 'hsa04110')

        Returns:
            Pathway data or None
        """
        try:
            endpoint = f"/get/{pathway_id}"
            response = self.get(endpoint)
            if "text" in response:
                return self._parse_kegg_response(response["text"])
            return response
        except Exception as e:
            logger.error(f"Failed to get pathway {pathway_id}: {e}")
            return None

    def find_pathways(self, keyword: str) -> List[str]:
        """
        Find pathways by keyword.

        Args:
            keyword: Search keyword

        Returns:
            List of pathway IDs
        """
        try:
            endpoint = f"/find/pathway/{keyword}"
            response = self.get(endpoint)
            if "text" in response:
                pathways = []
                for line in response["text"].split("\n"):
                    if line:
                        pathway_id = line.split("\t")[0]
                        pathways.append(pathway_id)
                return pathways
            return []
        except Exception as e:
            logger.error(f"Failed to find pathways for {keyword}: {e}")
            return []

    def get_genes_in_pathway(
        self, pathway_id: str, organism: str = "hsa"
    ) -> List[str]:
        """
        Get genes in a pathway.

        Args:
            pathway_id: KEGG pathway ID
            organism: Organism code (e.g., 'hsa' for human)

        Returns:
            List of gene IDs
        """
        try:
            # Ensure pathway ID has organism prefix
            if not pathway_id.startswith(organism):
                pathway_id = f"{organism}{pathway_id}"

            endpoint = f"/link/genes/{pathway_id}"
            response = self.get(endpoint)
            if "text" in response:
                genes = []
                for line in response["text"].split("\n"):
                    if line:
                        parts = line.split("\t")
                        if len(parts) >= 2:
                            genes.append(parts[1])
                return genes
            return []
        except Exception as e:
            logger.error(f"Failed to get genes for pathway {pathway_id}: {e}")
            return []

    def get_pathways_for_gene(
        self, gene_id: str, organism: str = "hsa"
    ) -> List[str]:
        """
        Get pathways for a gene.

        Args:
            gene_id: Gene ID (e.g., 'TP53')
            organism: Organism code

        Returns:
            List of pathway IDs
        """
        try:
            # Convert gene symbol to KEGG gene ID if needed
            if not gene_id.startswith(organism):
                gene_id = f"{organism}:{gene_id}"

            endpoint = f"/link/pathway/{gene_id}"
            response = self.get(endpoint)
            if "text" in response:
                pathways = []
                for line in response["text"].split("\n"):
                    if line:
                        parts = line.split("\t")
                        if len(parts) >= 2:
                            pathways.append(parts[1])
                return pathways
            return []
        except Exception as e:
            logger.error(f"Failed to get pathways for gene {gene_id}: {e}")
            return []

    def get_compound(self, compound_id: str) -> Optional[Dict[str, Any]]:
        """
        Get compound information.

        Args:
            compound_id: KEGG compound ID (e.g., 'C00001')

        Returns:
            Compound data or None
        """
        try:
            endpoint = f"/get/{compound_id}"
            response = self.get(endpoint)
            if "text" in response:
                return self._parse_kegg_response(response["text"])
            return response
        except Exception as e:
            logger.error(f"Failed to get compound {compound_id}: {e}")
            return None

    def find_compounds(self, keyword: str) -> List[str]:
        """
        Find compounds by keyword.

        Args:
            keyword: Search keyword

        Returns:
            List of compound IDs
        """
        try:
            endpoint = f"/find/compound/{keyword}"
            response = self.get(endpoint)
            if "text" in response:
                compounds = []
                for line in response["text"].split("\n"):
                    if line:
                        compound_id = line.split("\t")[0]
                        compounds.append(compound_id)
                return compounds
            return []
        except Exception as e:
            logger.error(f"Failed to find compounds for {keyword}: {e}")
            return []

    def get_drug(self, drug_id: str) -> Optional[Dict[str, Any]]:
        """
        Get drug information.

        Args:
            drug_id: KEGG drug ID (e.g., 'D00001')

        Returns:
            Drug data or None
        """
        try:
            endpoint = f"/get/{drug_id}"
            response = self.get(endpoint)
            if "text" in response:
                return self._parse_kegg_response(response["text"])
            return response
        except Exception as e:
            logger.error(f"Failed to get drug {drug_id}: {e}")
            return None

    def get_disease(self, disease_id: str) -> Optional[Dict[str, Any]]:
        """
        Get disease information.

        Args:
            disease_id: KEGG disease ID (e.g., 'H00001')

        Returns:
            Disease data or None
        """
        try:
            endpoint = f"/get/{disease_id}"
            response = self.get(endpoint)
            if "text" in response:
                return self._parse_kegg_response(response["text"])
            return response
        except Exception as e:
            logger.error(f"Failed to get disease {disease_id}: {e}")
            return None

    def convert_gene_id(
        self, gene_ids: List[str], target_db: str = "ncbi-geneid"
    ) -> Dict[str, str]:
        """
        Convert gene IDs to other database IDs.

        Args:
            gene_ids: List of KEGG gene IDs
            target_db: Target database (ncbi-geneid, uniprot, etc.)

        Returns:
            Mapping of KEGG IDs to target IDs
        """
        try:
            endpoint = f"/conv/{target_db}/{','.join(gene_ids)}"
            response = self.get(endpoint)
            mapping = {}
            if "text" in response:
                for line in response["text"].split("\n"):
                    if line:
                        parts = line.split("\t")
                        if len(parts) >= 2:
                            mapping[parts[0]] = parts[1]
            return mapping
        except Exception as e:
            logger.error(f"Failed to convert gene IDs: {e}")
            return {}
