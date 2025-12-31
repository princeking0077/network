"""Validation utilities for Network Pharmacology Platform."""

import re
from typing import Optional

try:
    from rdkit import Chem
    RDKIT_AVAILABLE = True
except ImportError:
    RDKIT_AVAILABLE = False


def validate_smiles(smiles: str) -> tuple[bool, Optional[str]]:
    """
    Validate SMILES string.

    Args:
        smiles: SMILES string to validate

    Returns:
        Tuple of (is_valid, error_message)
    """
    if not smiles or not isinstance(smiles, str):
        return False, "SMILES must be a non-empty string"

    if not RDKIT_AVAILABLE:
        # Basic validation without RDKit
        if len(smiles) < 1:
            return False, "SMILES is too short"
        return True, None

    try:
        mol = Chem.MolFromSmiles(smiles)
        if mol is None:
            return False, "Invalid SMILES structure"
        return True, None
    except Exception as e:
        return False, f"SMILES validation error: {str(e)}"


def validate_gene_symbol(gene_symbol: str) -> tuple[bool, Optional[str]]:
    """
    Validate gene symbol format.

    Args:
        gene_symbol: Gene symbol to validate

    Returns:
        Tuple of (is_valid, error_message)
    """
    if not gene_symbol or not isinstance(gene_symbol, str):
        return False, "Gene symbol must be a non-empty string"

    # Gene symbols are typically 1-15 characters, alphanumeric with hyphens
    pattern = r"^[A-Z0-9][A-Z0-9\-]{0,14}$"
    if not re.match(pattern, gene_symbol.upper()):
        return False, "Invalid gene symbol format (use uppercase letters, numbers, and hyphens)"

    return True, None


def validate_uniprot_id(uniprot_id: str) -> tuple[bool, Optional[str]]:
    """
    Validate UniProt ID format.

    Args:
        uniprot_id: UniProt ID to validate

    Returns:
        Tuple of (is_valid, error_message)
    """
    if not uniprot_id or not isinstance(uniprot_id, str):
        return False, "UniProt ID must be a non-empty string"

    # UniProt ID format: [A-Z0-9]{6,10}
    pattern = r"^[A-NR-Z][0-9]([A-Z][A-Z0-9]{2}[0-9]|[A-Z0-9]{2}[0-9][A-Z])[0-9]$|^[OPQ][0-9][A-Z0-9]{3}[0-9]$"

    if not re.match(pattern, uniprot_id):
        return False, "Invalid UniProt ID format"

    return True, None


def validate_species(species: str) -> tuple[bool, Optional[str]]:
    """
    Validate species name or taxonomy ID.

    Args:
        species: Species name or NCBI Taxonomy ID

    Returns:
        Tuple of (is_valid, error_message)
    """
    if not species or not isinstance(species, str):
        return False, "Species must be a non-empty string"

    # Check if it's a taxonomy ID (numeric)
    if species.isdigit():
        taxonomy_id = int(species)
        if taxonomy_id > 0:
            return True, None
        return False, "Taxonomy ID must be positive"

    # Check if it's a species name
    common_species = {
        "human", "homo sapiens", "mouse", "mus musculus",
        "rat", "rattus norvegicus", "zebrafish", "danio rerio",
        "fruit fly", "drosophila melanogaster", "worm", "c. elegans",
        "caenorhabditis elegans", "yeast", "saccharomyces cerevisiae"
    }

    if species.lower() in common_species:
        return True, None

    # Accept any string with letters (and possibly spaces/hyphens) as a species name
    if re.match(r"^[a-zA-Z][a-zA-Z\s\-\.]+$", species):
        return True, None

    return False, "Invalid species format"


def validate_pubchem_cid(cid: str) -> tuple[bool, Optional[str]]:
    """
    Validate PubChem CID format.

    Args:
        cid: PubChem Compound ID

    Returns:
        Tuple of (is_valid, error_message)
    """
    if not cid:
        return False, "CID cannot be empty"

    if not str(cid).isdigit():
        return False, "CID must be numeric"

    if int(cid) <= 0:
        return False, "CID must be positive"

    return True, None


def validate_kegg_id(kegg_id: str) -> tuple[bool, Optional[str]]:
    """
    Validate KEGG pathway/compound ID format.

    Args:
        kegg_id: KEGG ID to validate

    Returns:
        Tuple of (is_valid, error_message)
    """
    if not kegg_id or not isinstance(kegg_id, str):
        return False, "KEGG ID must be a non-empty string"

    # KEGG pathway: hsa00010, map00010, etc.
    # KEGG compound: C00001, D00001, etc.
    pattern = r"^([a-z]{2,4}\d{5}|[CD]\d{5}|[R]\d{5})$"

    if not re.match(pattern, kegg_id):
        return False, "Invalid KEGG ID format"

    return True, None


def validate_pdb_id(pdb_id: str) -> tuple[bool, Optional[str]]:
    """
    Validate PDB ID format.

    Args:
        pdb_id: PDB ID to validate

    Returns:
        Tuple of (is_valid, error_message)
    """
    if not pdb_id or not isinstance(pdb_id, str):
        return False, "PDB ID must be a non-empty string"

    # PDB ID format: 4 characters, alphanumeric
    pattern = r"^[0-9][A-Za-z0-9]{3}$"

    if not re.match(pattern, pdb_id):
        return False, "Invalid PDB ID format (must be 4 alphanumeric characters starting with a digit)"

    return True, None
