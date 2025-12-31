"""GeneCards scraper."""

from typing import Dict, List, Optional, Any
from .base_scraper import BaseScraper
from utils.logger import get_logger

logger = get_logger(__name__)


class GeneCardsScraper(BaseScraper):
    """Scraper for GeneCards database."""

    def __init__(self, **kwargs):
        """Initialize GeneCards scraper."""
        super().__init__(
            base_url="https://www.genecards.org",
            use_selenium=False,
            **kwargs,
        )

    def search_gene(self, gene_symbol: str) -> Optional[Dict[str, Any]]:
        """
        Search for a gene.

        Args:
            gene_symbol: Gene symbol

        Returns:
            Gene information or None
        """
        try:
            url = f"{self.base_url}/cgi-bin/carddisp.pl?gene={gene_symbol}"
            html = self.get_page(url)

            if not html:
                return None

            soup = self.parse_html(html)

            gene_info = {
                "gene_symbol": gene_symbol,
                "gene_name": None,
                "description": None,
                "aliases": [],
                "location": None,
                "function": None,
                "pathways": [],
                "diseases": [],
            }

            # Parse gene name
            gene_name_elem = soup.find("h1", id="geneCardName")
            if gene_name_elem:
                gene_info["gene_name"] = gene_name_elem.get_text(strip=True)

            # Parse description
            desc_elem = soup.find("div", id="summaries")
            if desc_elem:
                gene_info["description"] = desc_elem.get_text(strip=True)[:500]

            # Parse aliases
            aliases_section = soup.find("div", id="aliases")
            if aliases_section:
                alias_list = aliases_section.find_all("span", class_="gc-alias")
                gene_info["aliases"] = [a.get_text(strip=True) for a in alias_list]

            # Parse genomic location
            location_elem = soup.find("div", id="genomic_location")
            if location_elem:
                gene_info["location"] = location_elem.get_text(strip=True)

            # Parse function
            function_elem = soup.find("div", id="function")
            if function_elem:
                gene_info["function"] = function_elem.get_text(strip=True)[:500]

            # Parse pathways
            pathway_section = soup.find("div", id="pathways")
            if pathway_section:
                pathway_items = pathway_section.find_all("div", class_="gc-subsection-item")
                for item in pathway_items[:10]:  # Limit to top 10
                    pathway_name = item.get_text(strip=True)
                    if pathway_name:
                        gene_info["pathways"].append(pathway_name)

            # Parse associated diseases
            disease_section = soup.find("div", id="diseases")
            if disease_section:
                disease_items = disease_section.find_all("div", class_="gc-subsection-item")
                for item in disease_items[:10]:  # Limit to top 10
                    disease_name = item.get_text(strip=True)
                    if disease_name:
                        gene_info["diseases"].append(disease_name)

            return gene_info

        except Exception as e:
            logger.error(f"Failed to search gene {gene_symbol}: {e}")
            return None

    def get_gene_diseases(self, gene_symbol: str) -> List[Dict[str, Any]]:
        """
        Get diseases associated with a gene.

        Args:
            gene_symbol: Gene symbol

        Returns:
            List of associated diseases
        """
        try:
            gene_info = self.search_gene(gene_symbol)
            if not gene_info:
                return []

            diseases = []
            for disease_name in gene_info.get("diseases", []):
                diseases.append({
                    "gene_symbol": gene_symbol,
                    "disease_name": disease_name,
                    "source": "GeneCards",
                })

            return diseases

        except Exception as e:
            logger.error(f"Failed to get diseases for {gene_symbol}: {e}")
            return []

    def get_gene_pathways(self, gene_symbol: str) -> List[str]:
        """
        Get pathways for a gene.

        Args:
            gene_symbol: Gene symbol

        Returns:
            List of pathway names
        """
        try:
            gene_info = self.search_gene(gene_symbol)
            if not gene_info:
                return []

            return gene_info.get("pathways", [])

        except Exception as e:
            logger.error(f"Failed to get pathways for {gene_symbol}: {e}")
            return []

    def scrape(self, gene_symbol: str, **kwargs) -> Dict[str, Any]:
        """
        Main scraping method.

        Args:
            gene_symbol: Gene symbol
            **kwargs: Additional parameters

        Returns:
            Gene information
        """
        return self.search_gene(gene_symbol) or {}
