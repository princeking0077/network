"""Main workflow coordinator for network pharmacology analysis."""

import uuid
from datetime import datetime
from typing import Dict, List, Optional, Any
from database import DatabaseManager
from .compound_processor import CompoundProcessor
from .target_prediction import TargetPredictor
from .ppi_network import PPINetworkBuilder
from .pathway_analysis import PathwayAnalyzer
from utils.logger import get_logger, setup_logger

logger = get_logger(__name__)


class NetworkPharmacologyWorkflow:
    """Coordinate complete network pharmacology analysis workflow."""

    def __init__(
        self,
        db_path: str = "data/netpharm.db",
        use_scrapers: bool = True,
        config: Optional[Dict[str, Any]] = None,
    ):
        """
        Initialize workflow.

        Args:
            db_path: Path to database file
            use_scrapers: Whether to use web scrapers
            config: Configuration dictionary
        """
        # Setup logging
        setup_logger()

        # Initialize database
        self.db_manager = DatabaseManager(db_path=db_path)

        # Initialize components
        self.compound_processor = CompoundProcessor(self.db_manager)
        self.target_predictor = TargetPredictor(self.db_manager, use_scrapers)
        self.ppi_builder = PPINetworkBuilder(self.db_manager)
        self.pathway_analyzer = PathwayAnalyzer(self.db_manager)

        self.config = config or {}

    def run_analysis(
        self,
        compound_name: Optional[str] = None,
        smiles: Optional[str] = None,
        pubchem_cid: Optional[str] = None,
        disease: Optional[str] = None,
        species: str = "human",
        confidence_threshold: float = 0.5,
        max_targets: int = 100,
        ppi_confidence: float = 0.4,
        p_value_threshold: float = 0.05,
    ) -> Dict[str, Any]:
        """
        Run complete network pharmacology analysis.

        Args:
            compound_name: Compound name
            smiles: SMILES string
            pubchem_cid: PubChem CID
            disease: Disease name (optional, for additional filtering)
            species: Target species
            confidence_threshold: Minimum target prediction confidence
            max_targets: Maximum number of targets
            ppi_confidence: Minimum PPI confidence score
            p_value_threshold: Maximum p-value for pathway enrichment

        Returns:
            Complete analysis results
        """
        result_id = str(uuid.uuid4())[:8]
        start_time = datetime.now()

        logger.info("=" * 80)
        logger.info(f"Starting Network Pharmacology Analysis (ID: {result_id})")
        logger.info("=" * 80)

        results = {
            "result_id": result_id,
            "status": "running",
            "start_time": start_time.isoformat(),
            "parameters": {
                "compound_name": compound_name,
                "smiles": smiles,
                "pubchem_cid": pubchem_cid,
                "disease": disease,
                "species": species,
            },
            "compound": None,
            "targets": [],
            "ppi_network": None,
            "pathways": {},
            "summary": {},
        }

        try:
            # Step 1: Get compound information
            logger.info("Step 1/4: Retrieving compound information...")
            compound = self.compound_processor.get_compound(
                name=compound_name, smiles=smiles, pubchem_cid=pubchem_cid
            )

            if not compound:
                results["status"] = "failed"
                results["error"] = "Compound not found"
                logger.error("Compound not found. Analysis aborted.")
                return results

            results["compound"] = compound
            compound_smiles = compound.get("canonical_smiles") or compound.get("smiles")

            logger.info(f"Compound found: {compound.get('name')} (CID: {compound.get('pubchem_cid')})")

            # Step 2: Predict targets
            logger.info("Step 2/4: Predicting molecular targets...")
            targets = self.target_predictor.predict_targets(
                compound_id=compound["id"],
                smiles=compound_smiles,
                species=9606 if species == "human" else 10090,
                confidence_threshold=confidence_threshold,
                max_targets=max_targets,
            )

            results["targets"] = targets
            gene_symbols = [t["gene_symbol"] for t in targets]

            logger.info(f"Found {len(targets)} potential targets")

            if len(targets) == 0:
                logger.warning("No targets found. Skipping network and pathway analysis.")
                results["status"] = "completed"
                return results

            # Step 3: Build PPI network
            logger.info("Step 3/4: Building protein-protein interaction network...")
            ppi_network = self.ppi_builder.build_network(
                gene_symbols=gene_symbols,
                species=9606 if species == "human" else 10090,
                confidence_score=ppi_confidence,
                max_additional_nodes=50,
            )

            # Get network statistics
            network_stats = self.ppi_builder.get_network_stats(ppi_network)

            results["ppi_network"] = {
                "nodes": list(ppi_network.nodes()),
                "edges": [
                    {
                        "source": edge[0],
                        "target": edge[1],
                        "weight": edge[2].get("weight", 0),
                    }
                    for edge in ppi_network.edges(data=True)
                ],
                "stats": network_stats,
            }

            logger.info(
                f"Network built: {network_stats['num_nodes']} nodes, "
                f"{network_stats['num_edges']} edges"
            )

            # Step 4: Pathway enrichment analysis
            logger.info("Step 4/4: Performing pathway enrichment analysis...")
            pathway_results = self.pathway_analyzer.analyze_pathways(
                gene_symbols=gene_symbols,
                species=species,
                p_value_threshold=p_value_threshold,
            )

            results["pathways"] = pathway_results

            # Create summary
            pathway_summary = self.pathway_analyzer.summarize_enrichment(
                pathway_results, top_n=10
            )

            results["summary"] = {
                "compound_name": compound.get("name"),
                "num_targets": len(targets),
                "num_network_nodes": network_stats["num_nodes"],
                "num_network_edges": network_stats["num_edges"],
                "num_pathways": pathway_summary["total_pathways"],
                "top_pathways": pathway_summary["top_pathways"],
            }

            # Mark as completed
            results["status"] = "completed"
            end_time = datetime.now()
            results["end_time"] = end_time.isoformat()
            results["duration_seconds"] = (end_time - start_time).total_seconds()

            logger.info("=" * 80)
            logger.info("Analysis completed successfully!")
            logger.info(f"Duration: {results['duration_seconds']:.2f} seconds")
            logger.info("=" * 80)

            # Store results in database
            self._store_results(results)

            return results

        except Exception as e:
            logger.error(f"Analysis failed: {e}", exc_info=True)
            results["status"] = "failed"
            results["error"] = str(e)
            return results

    def _store_results(self, results: Dict[str, Any]):
        """Store analysis results in database."""
        try:
            compound_data = results.get("compound", {})

            self.db_manager.save_analysis_result(
                result_id=results["result_id"],
                compound_name=compound_data.get("name"),
                compound_id=compound_data.get("id"),
                species=results["parameters"].get("species"),
                targets_data=results.get("targets"),
                ppi_network_data=results.get("ppi_network"),
                pathways_data=results.get("pathways"),
                num_targets=len(results.get("targets", [])),
                num_interactions=len(results.get("ppi_network", {}).get("edges", [])),
                num_pathways=results.get("summary", {}).get("num_pathways", 0),
                status=results["status"],
                completed_at=datetime.now() if results["status"] == "completed" else None,
            )

            logger.info(f"Results stored with ID: {results['result_id']}")
        except Exception as e:
            logger.error(f"Failed to store results: {e}")

    def get_result(self, result_id: str) -> Optional[Dict[str, Any]]:
        """
        Retrieve analysis result by ID.

        Args:
            result_id: Result ID

        Returns:
            Analysis result or None
        """
        return self.db_manager.get_analysis_result(result_id)

    def cleanup(self):
        """Cleanup resources."""
        self.target_predictor.cleanup()
        self.db_manager.close()


def cli_main():
    """Command-line interface for running analysis."""
    import argparse

    parser = argparse.ArgumentParser(
        description="Network Pharmacology Analysis Platform"
    )
    parser.add_argument("--compound", help="Compound name")
    parser.add_argument("--smiles", help="SMILES string")
    parser.add_argument("--cid", help="PubChem CID")
    parser.add_argument("--disease", help="Disease name")
    parser.add_argument("--species", default="human", help="Species (default: human)")
    parser.add_argument(
        "--confidence", type=float, default=0.5, help="Target confidence threshold"
    )
    parser.add_argument(
        "--max-targets", type=int, default=100, help="Maximum number of targets"
    )
    parser.add_argument("--no-scrapers", action="store_true", help="Disable web scrapers")
    parser.add_argument("--output", help="Output JSON file")

    args = parser.parse_args()

    # Run analysis
    workflow = NetworkPharmacologyWorkflow(use_scrapers=not args.no_scrapers)

    results = workflow.run_analysis(
        compound_name=args.compound,
        smiles=args.smiles,
        pubchem_cid=args.cid,
        disease=args.disease,
        species=args.species,
        confidence_threshold=args.confidence,
        max_targets=args.max_targets,
    )

    # Output results
    if args.output:
        import json
        with open(args.output, "w") as f:
            json.dump(results, f, indent=2)
        print(f"Results saved to {args.output}")
    else:
        print("\n=== Analysis Summary ===")
        print(f"Status: {results['status']}")
        if results["status"] == "completed":
            summary = results["summary"]
            print(f"Compound: {summary['compound_name']}")
            print(f"Targets found: {summary['num_targets']}")
            print(f"Network nodes: {summary['num_network_nodes']}")
            print(f"Network edges: {summary['num_network_edges']}")
            print(f"Pathways found: {summary['num_pathways']}")
            print("\nTop pathways:")
            for i, pathway in enumerate(summary["top_pathways"][:5], 1):
                print(f"{i}. {pathway['pathway_name']} (p={pathway.get('p_value', 'N/A')})")

    workflow.cleanup()


if __name__ == "__main__":
    cli_main()
