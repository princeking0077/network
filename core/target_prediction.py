"""Target prediction module."""

from typing import Dict, List, Optional, Any
from api_clients import ChEMBLClient, STRINGClient, UniProtClient
from scrapers import SwissTargetScraper, TargetNetScraper
from database import DatabaseManager
from utils.logger import get_logger

logger = get_logger(__name__)


class TargetPredictor:
    """Predict molecular targets for compounds."""

    def __init__(
        self,
        db_manager: Optional[DatabaseManager] = None,
        use_scrapers: bool = True,
    ):
        """
        Initialize target predictor.

        Args:
            db_manager: Database manager instance
            use_scrapers: Whether to use web scrapers for prediction
        """
        self.db_manager = db_manager or DatabaseManager()
        self.use_scrapers = use_scrapers

        # Initialize API clients
        self.chembl = ChEMBLClient()
        self.string = STRINGClient()
        self.uniprot = UniProtClient()

        # Initialize scrapers (only if needed)
        self.swiss_target = None
        self.targetnet = None

    def predict_targets(
        self,
        compound_id: int,
        smiles: str,
        species: int = 9606,
        confidence_threshold: float = 0.5,
        max_targets: int = 100,
        use_experimental: bool = True,
        use_predicted: bool = True,
    ) -> List[Dict[str, Any]]:
        """
        Predict targets for a compound using multiple methods.

        Args:
            compound_id: Database compound ID
            smiles: SMILES string
            species: NCBI Taxonomy ID (default: 9606 for human)
            confidence_threshold: Minimum confidence score (0-1)
            max_targets: Maximum number of targets to return
            use_experimental: Include experimental data from ChEMBL
            use_predicted: Include predicted targets

        Returns:
            List of target predictions
        """
        all_targets = {}

        # 1. Get experimental data from ChEMBL
        if use_experimental:
            logger.info("Fetching experimental targets from ChEMBL...")
            chembl_targets = self._get_chembl_targets(smiles)
            for target in chembl_targets:
                gene_symbol = target.get("gene_symbol")
                if gene_symbol:
                    if gene_symbol not in all_targets:
                        all_targets[gene_symbol] = {
                            "gene_symbol": gene_symbol,
                            "protein_name": target.get("protein_name"),
                            "uniprot_id": target.get("uniprot_id"),
                            "confidence_score": target.get("confidence_score", 0.9),
                            "evidence_type": "experimental",
                            "sources": [],
                            "activities": [],
                        }
                    all_targets[gene_symbol]["sources"].append("ChEMBL")
                    if target.get("activity"):
                        all_targets[gene_symbol]["activities"].append(target["activity"])

        # 2. Get predicted targets
        if use_predicted:
            # SwissTargetPrediction
            if self.use_scrapers:
                logger.info("Predicting targets with SwissTargetPrediction...")
                swiss_targets = self._get_swiss_targets(smiles)
                for target in swiss_targets:
                    gene_symbol = target.get("gene_symbol")
                    if gene_symbol:
                        if gene_symbol not in all_targets:
                            all_targets[gene_symbol] = {
                                "gene_symbol": gene_symbol,
                                "protein_name": target.get("target_name"),
                                "uniprot_id": target.get("uniprot_id"),
                                "confidence_score": target.get("probability", 0.0),
                                "evidence_type": "predicted",
                                "sources": [],
                                "activities": [],
                            }
                        else:
                            # Update confidence if higher
                            current_score = all_targets[gene_symbol]["confidence_score"]
                            new_score = target.get("probability", 0.0)
                            if new_score > current_score:
                                all_targets[gene_symbol]["confidence_score"] = new_score

                        all_targets[gene_symbol]["sources"].append("SwissTarget")

                # TargetNet
                logger.info("Predicting targets with TargetNet...")
                targetnet_targets = self._get_targetnet_targets(smiles)
                for target in targetnet_targets:
                    gene_symbol = target.get("gene_symbol")
                    if gene_symbol:
                        if gene_symbol not in all_targets:
                            all_targets[gene_symbol] = {
                                "gene_symbol": gene_symbol,
                                "protein_name": target.get("protein_name"),
                                "confidence_score": target.get("probability", 0.0),
                                "evidence_type": "predicted",
                                "sources": [],
                                "activities": [],
                            }
                        else:
                            current_score = all_targets[gene_symbol]["confidence_score"]
                            new_score = target.get("probability", 0.0)
                            if new_score > current_score:
                                all_targets[gene_symbol]["confidence_score"] = new_score

                        all_targets[gene_symbol]["sources"].append("TargetNet")

        # 3. Enrich with UniProt information
        logger.info("Enriching target information with UniProt...")
        for gene_symbol, target_data in all_targets.items():
            if not target_data.get("uniprot_id"):
                # Map gene symbol to UniProt ID
                mapping = self.uniprot.map_ids([gene_symbol], "Gene_Name", "UniProtKB")
                if gene_symbol in mapping:
                    target_data["uniprot_id"] = mapping[gene_symbol]

        # 4. Filter by confidence and limit
        filtered_targets = [
            t for t in all_targets.values()
            if t["confidence_score"] >= confidence_threshold
        ]

        # Sort by confidence score
        filtered_targets.sort(key=lambda x: x["confidence_score"], reverse=True)

        # Store in database
        for target_data in filtered_targets[:max_targets]:
            self._store_target(compound_id, target_data)

        logger.info(f"Found {len(filtered_targets[:max_targets])} targets for compound")
        return filtered_targets[:max_targets]

    def _get_chembl_targets(self, smiles: str) -> List[Dict[str, Any]]:
        """Get experimental targets from ChEMBL."""
        try:
            # Search for molecule
            molecules = self.chembl.search_molecule(smiles, limit=1)
            if not molecules:
                return []

            chembl_id = molecules[0].get("molecule_chembl_id")
            if not chembl_id:
                return []

            # Get activities
            activities = self.chembl.get_activities(chembl_id, limit=100)

            # Extract targets
            targets = []
            seen_targets = set()

            for activity in activities:
                target_chembl_id = activity.get("target_chembl_id")
                if not target_chembl_id or target_chembl_id in seen_targets:
                    continue

                # Get target details
                target_details = self.chembl.get_target(target_chembl_id)
                if target_details:
                    gene_names = target_details.get("target_components", [{}])[0].get("target_component_synonyms", [])
                    gene_symbol = gene_names[0] if gene_names else None

                    if gene_symbol:
                        targets.append({
                            "gene_symbol": gene_symbol,
                            "protein_name": target_details.get("pref_name"),
                            "uniprot_id": target_details.get("target_components", [{}])[0].get("accession"),
                            "confidence_score": 0.9,  # Experimental data
                            "activity": {
                                "type": activity.get("standard_type"),
                                "value": activity.get("standard_value"),
                                "unit": activity.get("standard_units"),
                            },
                        })
                        seen_targets.add(target_chembl_id)

            return targets
        except Exception as e:
            logger.error(f"Failed to get ChEMBL targets: {e}")
            return []

    def _get_swiss_targets(self, smiles: str) -> List[Dict[str, Any]]:
        """Get predicted targets from SwissTargetPrediction."""
        try:
            if self.swiss_target is None:
                self.swiss_target = SwissTargetScraper()

            predictions = self.swiss_target.predict_targets(smiles)
            return predictions
        except Exception as e:
            logger.error(f"Failed to get SwissTarget predictions: {e}")
            return []

    def _get_targetnet_targets(self, smiles: str) -> List[Dict[str, Any]]:
        """Get predicted targets from TargetNet."""
        try:
            if self.targetnet is None:
                self.targetnet = TargetNetScraper()

            predictions = self.targetnet.predict_targets(smiles, top_k=50)
            return predictions
        except Exception as e:
            logger.error(f"Failed to get TargetNet predictions: {e}")
            return []

    def _store_target(self, compound_id: int, target_data: Dict[str, Any]):
        """Store target and compound-target association in database."""
        try:
            # Add target to database
            target = self.db_manager.add_target(
                gene_symbol=target_data["gene_symbol"],
                protein_name=target_data.get("protein_name"),
                uniprot_id=target_data.get("uniprot_id"),
                organism="Homo sapiens",
                organism_id=9606,
                source=",".join(target_data.get("sources", [])),
            )

            # Add compound-target association
            self.db_manager.add_compound_target(
                compound_id=compound_id,
                target_id=target.id,
                prediction_score=target_data["confidence_score"],
                evidence_type=target_data.get("evidence_type", "predicted"),
                source=",".join(target_data.get("sources", [])),
            )

        except Exception as e:
            logger.error(f"Failed to store target: {e}")

    def cleanup(self):
        """Cleanup scraper resources."""
        if self.swiss_target:
            self.swiss_target.cleanup()
        if self.targetnet:
            self.targetnet.cleanup()
