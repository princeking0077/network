"""UniProt API client."""

from typing import Dict, List, Optional, Any
from .base_client import BaseAPIClient
from utils.logger import get_logger

logger = get_logger(__name__)


class UniProtClient(BaseAPIClient):
    """Client for UniProt REST API."""

    def __init__(self, **kwargs):
        """Initialize UniProt client."""
        super().__init__(
            base_url="https://rest.uniprot.org",
            rate_limit=0.5,
            **kwargs,
        )

    def search_proteins(
        self,
        query: str,
        organism: str = "human",
        limit: int = 10,
        reviewed: bool = True,
    ) -> List[Dict[str, Any]]:
        """
        Search proteins.

        Args:
            query: Search query (gene name, protein name, etc.)
            organism: Organism name or taxonomy ID
            limit: Maximum number of results
            reviewed: Only return reviewed (Swiss-Prot) entries

        Returns:
            List of proteins
        """
        try:
            # Build query string
            query_parts = [query]
            if organism:
                query_parts.append(f"(organism_name:{organism})")
            if reviewed:
                query_parts.append("(reviewed:true)")

            full_query = " AND ".join(query_parts)

            endpoint = "/uniprotkb/search"
            params = {"query": full_query, "size": limit, "format": "json"}

            result = self.get(endpoint, params=params)
            return result.get("results", [])
        except Exception as e:
            logger.error(f"Failed to search proteins: {e}")
            return []

    def get_protein(self, uniprot_id: str) -> Optional[Dict[str, Any]]:
        """
        Get protein information by UniProt ID.

        Args:
            uniprot_id: UniProt accession ID

        Returns:
            Protein data or None
        """
        try:
            endpoint = f"/uniprotkb/{uniprot_id}"
            params = {"format": "json"}
            return self.get(endpoint, params=params)
        except Exception as e:
            logger.error(f"Failed to get protein {uniprot_id}: {e}")
            return None

    def get_protein_sequence(self, uniprot_id: str) -> Optional[str]:
        """
        Get protein sequence.

        Args:
            uniprot_id: UniProt accession ID

        Returns:
            Protein sequence or None
        """
        try:
            endpoint = f"/uniprotkb/{uniprot_id}.fasta"
            response = self.session.get(
                self._build_url(endpoint), timeout=self.timeout
            )
            response.raise_for_status()

            # Parse FASTA format
            lines = response.text.split("\n")
            sequence = "".join(line.strip() for line in lines if not line.startswith(">"))
            return sequence
        except Exception as e:
            logger.error(f"Failed to get sequence for {uniprot_id}: {e}")
            return None

    def map_ids(
        self,
        ids: List[str],
        from_db: str = "Gene_Name",
        to_db: str = "UniProtKB",
    ) -> Dict[str, str]:
        """
        Map IDs between databases.

        Args:
            ids: List of source IDs
            from_db: Source database (Gene_Name, UniProtKB_AC-ID, etc.)
            to_db: Target database (UniProtKB, KEGG, Ensembl, etc.)

        Returns:
            Mapping dictionary
        """
        try:
            endpoint = "/idmapping/run"
            data = {"from": from_db, "to": to_db, "ids": ",".join(ids)}

            # Submit job
            job_response = self.post(endpoint, data=data)
            job_id = job_response.get("jobId")

            if not job_id:
                logger.error("Failed to submit ID mapping job")
                return {}

            # Poll for results
            import time
            max_attempts = 30
            for _ in range(max_attempts):
                status_endpoint = f"/idmapping/status/{job_id}"
                status = self.get(status_endpoint)

                if "results" in status or "failedIds" in status:
                    # Job completed
                    results_endpoint = f"/idmapping/results/{job_id}"
                    results = self.get(results_endpoint)

                    mapping = {}
                    for result in results.get("results", []):
                        from_id = result.get("from")
                        to_id = result.get("to")
                        if from_id and to_id:
                            # Handle Swiss-Prot IDs
                            if isinstance(to_id, dict):
                                to_id = to_id.get("primaryAccession", "")
                            mapping[from_id] = to_id

                    return mapping

                time.sleep(1)

            logger.error("ID mapping job timed out")
            return {}

        except Exception as e:
            logger.error(f"Failed to map IDs: {e}")
            return {}

    def get_protein_interactions(self, uniprot_id: str) -> List[Dict[str, Any]]:
        """
        Get protein interactions from UniProt.

        Args:
            uniprot_id: UniProt accession ID

        Returns:
            List of interactions
        """
        try:
            protein = self.get_protein(uniprot_id)
            if not protein:
                return []

            interactions = []
            comments = protein.get("comments", [])

            for comment in comments:
                if comment.get("commentType") == "INTERACTION":
                    interactions.extend(comment.get("interactions", []))

            return interactions
        except Exception as e:
            logger.error(f"Failed to get interactions for {uniprot_id}: {e}")
            return []

    def get_protein_function(self, uniprot_id: str) -> Optional[str]:
        """
        Get protein function description.

        Args:
            uniprot_id: UniProt accession ID

        Returns:
            Function description or None
        """
        try:
            protein = self.get_protein(uniprot_id)
            if not protein:
                return None

            comments = protein.get("comments", [])
            for comment in comments:
                if comment.get("commentType") == "FUNCTION":
                    texts = comment.get("texts", [])
                    if texts:
                        return texts[0].get("value", "")

            return None
        except Exception as e:
            logger.error(f"Failed to get function for {uniprot_id}: {e}")
            return None
