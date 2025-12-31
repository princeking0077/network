"""Pathway enrichment analysis module."""

from typing import Dict, List, Optional, Any
from api_clients import KEGGClient, ReactomeClient, EnrichrClient, STRINGClient
from database import DatabaseManager
from utils.logger import get_logger

logger = get_logger(__name__)


class PathwayAnalyzer:
    """Perform pathway enrichment analysis."""

    def __init__(self, db_manager: Optional[DatabaseManager] = None):
        """
        Initialize pathway analyzer.

        Args:
            db_manager: Database manager instance
        """
        self.db_manager = db_manager or DatabaseManager()
        self.kegg = KEGGClient()
        self.reactome = ReactomeClient()
        self.enrichr = EnrichrClient()
        self.string = STRINGClient()

    def analyze_pathways(
        self,
        gene_symbols: List[str],
        species: str = "human",
        p_value_threshold: float = 0.05,
        databases: Optional[List[str]] = None,
    ) -> Dict[str, List[Dict[str, Any]]]:
        """
        Perform pathway enrichment analysis across multiple databases.

        Args:
            gene_symbols: List of gene symbols
            species: Species name or ID
            p_value_threshold: Maximum p-value for significance
            databases: List of databases to use (None for all)

        Returns:
            Dictionary mapping database names to enrichment results
        """
        if databases is None:
            databases = ["STRING", "KEGG", "Reactome", "Enrichr"]

        results = {}

        logger.info(f"Performing pathway enrichment for {len(gene_symbols)} genes...")

        # STRING enrichment
        if "STRING" in databases:
            logger.info("Running STRING enrichment...")
            results["STRING"] = self._string_enrichment(gene_symbols, p_value_threshold)

        # KEGG enrichment
        if "KEGG" in databases:
            logger.info("Running KEGG enrichment...")
            results["KEGG"] = self._kegg_enrichment(gene_symbols, species)

        # Reactome enrichment
        if "Reactome" in databases:
            logger.info("Running Reactome enrichment...")
            results["Reactome"] = self._reactome_enrichment(gene_symbols, species)

        # Enrichr enrichment
        if "Enrichr" in databases:
            logger.info("Running Enrichr enrichment...")
            results["Enrichr"] = self._enrichr_enrichment(gene_symbols, p_value_threshold)

        # Store results in database
        self._store_pathways(results)

        return results

    def _string_enrichment(
        self, gene_symbols: List[str], p_value_threshold: float
    ) -> List[Dict[str, Any]]:
        """Get pathway enrichment from STRING."""
        try:
            enrichment = self.string.get_enrichment(gene_symbols, species=9606)

            if not isinstance(enrichment, list):
                return []

            # Filter and format results
            pathways = []
            for entry in enrichment:
                if entry.get("category") in ["KEGG", "Reactome", "WikiPathways"]:
                    p_value = entry.get("p_value", 1.0)
                    if p_value <= p_value_threshold:
                        pathways.append({
                            "pathway_id": entry.get("term"),
                            "pathway_name": entry.get("description"),
                            "category": entry.get("category"),
                            "p_value": p_value,
                            "fdr": entry.get("fdr"),
                            "num_genes": entry.get("number_of_genes"),
                            "genes": entry.get("inputGenes", "").split(","),
                        })

            pathways.sort(key=lambda x: x["p_value"])
            return pathways

        except Exception as e:
            logger.error(f"STRING enrichment failed: {e}")
            return []

    def _kegg_enrichment(
        self, gene_symbols: List[str], species: str
    ) -> List[Dict[str, Any]]:
        """Get KEGG pathway enrichment."""
        try:
            organism_code = "hsa" if species == "human" else "mmu"

            # Get pathways for each gene
            gene_pathways = {}
            for gene in gene_symbols:
                pathways = self.kegg.get_pathways_for_gene(gene, organism=organism_code)
                for pathway_id in pathways:
                    if pathway_id not in gene_pathways:
                        gene_pathways[pathway_id] = []
                    gene_pathways[pathway_id].append(gene)

            # Get pathway details
            enriched_pathways = []
            for pathway_id, genes in gene_pathways.items():
                pathway_info = self.kegg.get_pathway(pathway_id)

                if pathway_info:
                    enriched_pathways.append({
                        "pathway_id": pathway_id,
                        "pathway_name": pathway_info.get("NAME", pathway_id),
                        "category": "KEGG",
                        "num_genes": len(genes),
                        "genes": genes,
                        "description": pathway_info.get("DESCRIPTION", ""),
                    })

            enriched_pathways.sort(key=lambda x: x["num_genes"], reverse=True)
            return enriched_pathways

        except Exception as e:
            logger.error(f"KEGG enrichment failed: {e}")
            return []

    def _reactome_enrichment(
        self, gene_symbols: List[str], species: str
    ) -> List[Dict[str, Any]]:
        """Get Reactome pathway enrichment."""
        try:
            species_name = "Homo sapiens" if species == "human" else species

            # Perform enrichment analysis
            analysis = self.reactome.pathway_enrichment_analysis(
                gene_symbols, species=species_name
            )

            if not analysis or "summary" not in analysis:
                return []

            token = analysis["summary"].get("token")
            if not token:
                return []

            # Get enriched pathways
            pathways = self.reactome.get_enrichment_pathways(token, p_value=0.05)

            enriched_pathways = []
            for pathway in pathways:
                enriched_pathways.append({
                    "pathway_id": pathway.get("stId"),
                    "pathway_name": pathway.get("name"),
                    "category": "Reactome",
                    "p_value": pathway.get("entities", {}).get("pValue"),
                    "fdr": pathway.get("entities", {}).get("fdr"),
                    "num_genes": pathway.get("entities", {}).get("found"),
                    "genes": pathway.get("entities", {}).get("identifiers", []),
                })

            enriched_pathways.sort(key=lambda x: x.get("p_value", 1))
            return enriched_pathways

        except Exception as e:
            logger.error(f"Reactome enrichment failed: {e}")
            return []

    def _enrichr_enrichment(
        self, gene_symbols: List[str], p_value_threshold: float
    ) -> List[Dict[str, Any]]:
        """Get enrichment from Enrichr."""
        try:
            # Use multiple libraries
            libraries = [
                "KEGG_2021_Human",
                "Reactome_2022",
                "WikiPathways_2021_Human",
                "GO_Biological_Process_2021",
            ]

            enrichment_results = self.enrichr.enrich_multiple_libraries(
                gene_symbols, libraries
            )

            all_pathways = []
            for library, results in enrichment_results.items():
                for result in results:
                    p_value = result.get("adjusted_p_value", 1.0)
                    if p_value <= p_value_threshold:
                        all_pathways.append({
                            "pathway_id": result.get("term"),
                            "pathway_name": result.get("term"),
                            "category": library,
                            "p_value": p_value,
                            "combined_score": result.get("combined_score"),
                            "genes": result.get("overlapping_genes", []),
                        })

            all_pathways.sort(key=lambda x: x["p_value"])
            return all_pathways[:50]  # Top 50

        except Exception as e:
            logger.error(f"Enrichr enrichment failed: {e}")
            return []

    def _store_pathways(self, results: Dict[str, List[Dict[str, Any]]]):
        """Store pathway results in database."""
        try:
            for database, pathways in results.items():
                for pathway_data in pathways:
                    # Add pathway
                    pathway = self.db_manager.add_pathway(
                        pathway_id=pathway_data.get("pathway_id", ""),
                        name=pathway_data.get("pathway_name", ""),
                        description=pathway_data.get("description", ""),
                        category=pathway_data.get("category", ""),
                        database=database,
                    )

                    # Add pathway-protein associations
                    for gene_symbol in pathway_data.get("genes", []):
                        # Get protein from database
                        target = self.db_manager.get_target(gene_symbol=gene_symbol)
                        if target:
                            # Find or create protein entry
                            protein = self.db_manager.add_protein(
                                uniprot_id=target.uniprot_id or gene_symbol,
                                gene_symbol=gene_symbol,
                                organism=target.organism,
                                organism_id=target.organism_id,
                                source=database,
                            )

                            # Add association
                            self.db_manager.add_pathway_protein(
                                pathway_id=pathway.id,
                                protein_id=protein.id,
                                source=database,
                            )

            logger.info("Pathway results stored in database")
        except Exception as e:
            logger.error(f"Failed to store pathways: {e}")

    def get_pathway_genes(self, pathway_id: str, database: str = "KEGG") -> List[str]:
        """
        Get genes involved in a specific pathway.

        Args:
            pathway_id: Pathway ID
            database: Database name (KEGG, Reactome, etc.)

        Returns:
            List of gene symbols
        """
        try:
            if database == "KEGG":
                return self.kegg.get_genes_in_pathway(pathway_id)
            elif database == "Reactome":
                participants = self.reactome.get_pathway_participants(pathway_id)
                return [p.get("geneName", [None])[0] for p in participants if p.get("geneName")]
            return []
        except Exception as e:
            logger.error(f"Failed to get pathway genes: {e}")
            return []

    def summarize_enrichment(
        self, results: Dict[str, List[Dict[str, Any]]], top_n: int = 10
    ) -> Dict[str, Any]:
        """
        Summarize enrichment results.

        Args:
            results: Enrichment results from analyze_pathways
            top_n: Number of top pathways to include

        Returns:
            Summary dictionary
        """
        summary = {
            "total_pathways": 0,
            "pathways_by_database": {},
            "top_pathways": [],
        }

        all_pathways = []
        for database, pathways in results.items():
            summary["pathways_by_database"][database] = len(pathways)
            summary["total_pathways"] += len(pathways)

            for pathway in pathways:
                pathway["database"] = database
                all_pathways.append(pathway)

        # Sort all pathways by p-value and take top N
        all_pathways.sort(key=lambda x: x.get("p_value", 1))
        summary["top_pathways"] = all_pathways[:top_n]

        return summary
