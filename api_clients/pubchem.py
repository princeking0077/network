"""PubChem API client."""

from typing import Dict, List, Optional, Any
from .base_client import BaseAPIClient
from utils.logger import get_logger

logger = get_logger(__name__)


class PubChemClient(BaseAPIClient):
    """Client for PubChem PUG-REST API."""

    def __init__(self, **kwargs):
        """Initialize PubChem client."""
        super().__init__(
            base_url="https://pubchem.ncbi.nlm.nih.gov/rest/pug",
            rate_limit=0.2,  # 5 requests per second
            **kwargs,
        )

    def get_compound_by_name(self, name: str) -> Optional[Dict[str, Any]]:
        """
        Get compound information by name.

        Args:
            name: Compound name

        Returns:
            Compound data or None if not found
        """
        try:
            endpoint = f"/compound/name/{name}/JSON"
            result = self.get(endpoint)
            return result.get("PC_Compounds", [{}])[0] if result else None
        except Exception as e:
            logger.error(f"Failed to get compound by name {name}: {e}")
            return None

    def get_compound_by_cid(self, cid: int) -> Optional[Dict[str, Any]]:
        """
        Get compound information by CID.

        Args:
            cid: PubChem Compound ID

        Returns:
            Compound data or None if not found
        """
        try:
            endpoint = f"/compound/cid/{cid}/JSON"
            result = self.get(endpoint)
            return result.get("PC_Compounds", [{}])[0] if result else None
        except Exception as e:
            logger.error(f"Failed to get compound by CID {cid}: {e}")
            return None

    def get_compound_by_smiles(self, smiles: str) -> Optional[Dict[str, Any]]:
        """
        Get compound information by SMILES.

        Args:
            smiles: SMILES string

        Returns:
            Compound data or None if not found
        """
        try:
            endpoint = f"/compound/smiles/{smiles}/JSON"
            result = self.get(endpoint)
            return result.get("PC_Compounds", [{}])[0] if result else None
        except Exception as e:
            logger.error(f"Failed to get compound by SMILES: {e}")
            return None

    def get_properties(
        self,
        cid: int,
        properties: Optional[List[str]] = None,
    ) -> Optional[Dict[str, Any]]:
        """
        Get compound properties.

        Args:
            cid: PubChem Compound ID
            properties: List of properties to retrieve

        Returns:
            Properties data
        """
        if properties is None:
            properties = [
                "MolecularFormula",
                "MolecularWeight",
                "CanonicalSMILES",
                "InChI",
                "InChIKey",
                "IUPACName",
                "XLogP",
                "TPSA",
                "HBondDonorCount",
                "HBondAcceptorCount",
                "RotatableBondCount",
            ]

        try:
            props_str = ",".join(properties)
            endpoint = f"/compound/cid/{cid}/property/{props_str}/JSON"
            result = self.get(endpoint)
            properties_data = result.get("PropertyTable", {}).get("Properties", [])
            return properties_data[0] if properties_data else None
        except Exception as e:
            logger.error(f"Failed to get properties for CID {cid}: {e}")
            return None

    def search_compounds(
        self, query: str, max_results: int = 10
    ) -> List[Dict[str, Any]]:
        """
        Search compounds by query string.

        Args:
            query: Search query
            max_results: Maximum number of results

        Returns:
            List of compound data
        """
        try:
            # Get CIDs first
            endpoint = f"/compound/name/{query}/cids/JSON"
            params = {"MaxRecords": max_results}
            result = self.get(endpoint, params=params)
            cids = result.get("IdentifierList", {}).get("CID", [])

            # Get compound data for each CID
            compounds = []
            for cid in cids[:max_results]:
                compound = self.get_compound_by_cid(cid)
                if compound:
                    compounds.append(compound)

            return compounds
        except Exception as e:
            logger.error(f"Failed to search compounds with query {query}: {e}")
            return []

    def get_synonyms(self, cid: int) -> List[str]:
        """
        Get compound synonyms.

        Args:
            cid: PubChem Compound ID

        Returns:
            List of synonyms
        """
        try:
            endpoint = f"/compound/cid/{cid}/synonyms/JSON"
            result = self.get(endpoint)
            synonyms_data = result.get("InformationList", {}).get("Information", [])
            if synonyms_data:
                return synonyms_data[0].get("Synonym", [])
            return []
        except Exception as e:
            logger.error(f"Failed to get synonyms for CID {cid}: {e}")
            return []

    def get_bioactivities(self, cid: int) -> List[Dict[str, Any]]:
        """
        Get bioactivity data for a compound.

        Args:
            cid: PubChem Compound ID

        Returns:
            List of bioactivity assays
        """
        try:
            endpoint = f"/compound/cid/{cid}/assaysummary/JSON"
            result = self.get(endpoint)
            return result.get("Table", {}).get("Row", [])
        except Exception as e:
            logger.error(f"Failed to get bioactivities for CID {cid}: {e}")
            return []
