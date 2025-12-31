"""ChEMBL API client."""

from typing import Dict, List, Optional, Any
from .base_client import BaseAPIClient
from utils.logger import get_logger

logger = get_logger(__name__)


class ChEMBLClient(BaseAPIClient):
    """Client for ChEMBL REST API."""

    def __init__(self, **kwargs):
        """Initialize ChEMBL client."""
        super().__init__(
            base_url="https://www.ebi.ac.uk/chembl/api/data",
            rate_limit=1.0,  # 1 request per second
            **kwargs,
        )
        self.session.headers.update({"Accept": "application/json"})

    def search_molecule(self, query: str, limit: int = 10) -> List[Dict[str, Any]]:
        """
        Search molecules by name or SMILES.

        Args:
            query: Search query (name or SMILES)
            limit: Maximum number of results

        Returns:
            List of molecules
        """
        try:
            endpoint = "/molecule"
            params = {"molecule_synonyms__icontains": query, "limit": limit}
            result = self.get(endpoint, params=params)
            return result.get("molecules", [])
        except Exception as e:
            logger.error(f"Failed to search molecule {query}: {e}")
            return []

    def get_molecule_by_chembl_id(self, chembl_id: str) -> Optional[Dict[str, Any]]:
        """
        Get molecule by ChEMBL ID.

        Args:
            chembl_id: ChEMBL molecule ID

        Returns:
            Molecule data or None
        """
        try:
            endpoint = f"/molecule/{chembl_id}"
            return self.get(endpoint)
        except Exception as e:
            logger.error(f"Failed to get molecule {chembl_id}: {e}")
            return None

    def get_activities(
        self,
        chembl_id: str,
        activity_type: Optional[str] = None,
        limit: int = 100,
    ) -> List[Dict[str, Any]]:
        """
        Get bioactivity data for a molecule.

        Args:
            chembl_id: ChEMBL molecule ID
            activity_type: Type of activity (IC50, Ki, etc.)
            limit: Maximum number of results

        Returns:
            List of activities
        """
        try:
            endpoint = "/activity"
            params = {"molecule_chembl_id": chembl_id, "limit": limit}

            if activity_type:
                params["standard_type"] = activity_type

            result = self.get(endpoint, params=params)
            return result.get("activities", [])
        except Exception as e:
            logger.error(f"Failed to get activities for {chembl_id}: {e}")
            return []

    def get_targets_for_molecule(
        self, chembl_id: str, limit: int = 50
    ) -> List[Dict[str, Any]]:
        """
        Get targets for a molecule.

        Args:
            chembl_id: ChEMBL molecule ID
            limit: Maximum number of results

        Returns:
            List of targets
        """
        try:
            # Get activities first
            activities = self.get_activities(chembl_id, limit=limit)

            # Extract unique targets
            target_ids = set()
            for activity in activities:
                if "target_chembl_id" in activity:
                    target_ids.add(activity["target_chembl_id"])

            # Get target details
            targets = []
            for target_id in target_ids:
                target = self.get_target(target_id)
                if target:
                    targets.append(target)

            return targets
        except Exception as e:
            logger.error(f"Failed to get targets for {chembl_id}: {e}")
            return []

    def get_target(self, target_chembl_id: str) -> Optional[Dict[str, Any]]:
        """
        Get target information.

        Args:
            target_chembl_id: ChEMBL target ID

        Returns:
            Target data or None
        """
        try:
            endpoint = f"/target/{target_chembl_id}"
            return self.get(endpoint)
        except Exception as e:
            logger.error(f"Failed to get target {target_chembl_id}: {e}")
            return None

    def search_target(self, query: str, limit: int = 10) -> List[Dict[str, Any]]:
        """
        Search targets by name or gene symbol.

        Args:
            query: Search query
            limit: Maximum number of results

        Returns:
            List of targets
        """
        try:
            endpoint = "/target"
            params = {"pref_name__icontains": query, "limit": limit}
            result = self.get(endpoint, params=params)
            return result.get("targets", [])
        except Exception as e:
            logger.error(f"Failed to search target {query}: {e}")
            return []

    def get_molecule_properties(self, chembl_id: str) -> Optional[Dict[str, Any]]:
        """
        Get calculated properties for a molecule.

        Args:
            chembl_id: ChEMBL molecule ID

        Returns:
            Properties data or None
        """
        try:
            molecule = self.get_molecule_by_chembl_id(chembl_id)
            if molecule:
                return molecule.get("molecule_properties", {})
            return None
        except Exception as e:
            logger.error(f"Failed to get properties for {chembl_id}: {e}")
            return None
