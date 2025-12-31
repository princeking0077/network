"""Compound processing module."""

from typing import Dict, Optional, Any
from api_clients import PubChemClient, ChEMBLClient
from database import DatabaseManager
from utils.logger import get_logger
from utils.validators import validate_smiles

logger = get_logger(__name__)


class CompoundProcessor:
    """Process and retrieve compound information."""

    def __init__(self, db_manager: Optional[DatabaseManager] = None):
        """
        Initialize compound processor.

        Args:
            db_manager: Database manager instance
        """
        self.db_manager = db_manager or DatabaseManager()
        self.pubchem = PubChemClient()
        self.chembl = ChEMBLClient()

    def get_compound(
        self,
        name: Optional[str] = None,
        smiles: Optional[str] = None,
        pubchem_cid: Optional[str] = None,
        force_refresh: bool = False,
    ) -> Optional[Dict[str, Any]]:
        """
        Get compound information from multiple sources.

        Args:
            name: Compound name
            smiles: SMILES string
            pubchem_cid: PubChem CID
            force_refresh: Skip cache and fetch fresh data

        Returns:
            Compound information or None
        """
        try:
            # Check cache first
            if not force_refresh:
                if pubchem_cid:
                    cached = self.db_manager.get_compound(pubchem_cid=pubchem_cid)
                    if cached:
                        logger.info(f"Found compound in cache: {pubchem_cid}")
                        return self._compound_to_dict(cached)
                elif name:
                    cached = self.db_manager.get_compound(name=name)
                    if cached:
                        logger.info(f"Found compound in cache: {name}")
                        return self._compound_to_dict(cached)

            # Fetch from PubChem
            compound_data = {}

            if pubchem_cid:
                logger.info(f"Fetching compound from PubChem by CID: {pubchem_cid}")
                properties = self.pubchem.get_properties(int(pubchem_cid))
                if properties:
                    compound_data = self._parse_pubchem_properties(properties)
            elif name:
                logger.info(f"Fetching compound from PubChem by name: {name}")
                properties = self.pubchem.get_compound_by_name(name)
                if properties:
                    # Get detailed properties
                    props = properties.get("props", [])
                    cid = properties.get("id", {}).get("id", {}).get("cid")
                    if cid:
                        detailed = self.pubchem.get_properties(cid)
                        if detailed:
                            compound_data = self._parse_pubchem_properties(detailed)
            elif smiles:
                # Validate SMILES
                is_valid, error = validate_smiles(smiles)
                if not is_valid:
                    logger.error(f"Invalid SMILES: {error}")
                    return None

                logger.info(f"Fetching compound from PubChem by SMILES")
                properties = self.pubchem.get_compound_by_smiles(smiles)
                if properties:
                    props = properties.get("props", [])
                    cid = properties.get("id", {}).get("id", {}).get("cid")
                    if cid:
                        detailed = self.pubchem.get_properties(cid)
                        if detailed:
                            compound_data = self._parse_pubchem_properties(detailed)

            if not compound_data:
                logger.warning("Compound not found in PubChem")
                return None

            # Try to enrich with ChEMBL data
            try:
                if smiles or compound_data.get("canonical_smiles"):
                    chembl_smiles = smiles or compound_data.get("canonical_smiles")
                    chembl_compounds = self.chembl.search_molecule(chembl_smiles, limit=1)
                    if chembl_compounds:
                        chembl_id = chembl_compounds[0].get("molecule_chembl_id")
                        if chembl_id:
                            compound_data["chembl_id"] = chembl_id
            except Exception as e:
                logger.warning(f"Failed to fetch ChEMBL data: {e}")

            # Store in database
            compound_data["source"] = "PubChem"
            db_compound = self.db_manager.add_compound(**compound_data)

            return self._compound_to_dict(db_compound)

        except Exception as e:
            logger.error(f"Failed to get compound: {e}")
            return None

    def _parse_pubchem_properties(self, properties: Dict[str, Any]) -> Dict[str, Any]:
        """Parse PubChem properties into standard format."""
        return {
            "pubchem_cid": str(properties.get("CID", "")),
            "name": properties.get("Title", properties.get("IUPACName", "")),
            "molecular_formula": properties.get("MolecularFormula", ""),
            "molecular_weight": properties.get("MolecularWeight"),
            "canonical_smiles": properties.get("CanonicalSMILES", ""),
            "inchi": properties.get("InChI", ""),
            "inchikey": properties.get("InChIKey", ""),
            "logp": properties.get("XLogP"),
            "tpsa": properties.get("TPSA"),
            "hbd": properties.get("HBondDonorCount"),
            "hba": properties.get("HBondAcceptorCount"),
            "rotatable_bonds": properties.get("RotatableBondCount"),
        }

    def _compound_to_dict(self, compound) -> Dict[str, Any]:
        """Convert database compound model to dictionary."""
        if compound is None:
            return None

        return {
            "id": compound.id,
            "name": compound.name,
            "pubchem_cid": compound.pubchem_cid,
            "chembl_id": compound.chembl_id,
            "drugbank_id": compound.drugbank_id,
            "smiles": compound.smiles,
            "canonical_smiles": compound.canonical_smiles,
            "inchi": compound.inchi,
            "inchikey": compound.inchikey,
            "molecular_formula": compound.molecular_formula,
            "molecular_weight": compound.molecular_weight,
            "logp": compound.logp,
            "hbd": compound.hbd,
            "hba": compound.hba,
            "tpsa": compound.tpsa,
            "rotatable_bonds": compound.rotatable_bonds,
        }

    def get_compound_structure(self, compound_id: int) -> Optional[str]:
        """
        Get compound SMILES structure.

        Args:
            compound_id: Database compound ID

        Returns:
            SMILES string or None
        """
        with self.db_manager.get_session() as session:
            compound = session.query(self.db_manager.Compound).get(compound_id)
            if compound:
                return compound.canonical_smiles or compound.smiles
        return None
