"""SwissTargetPrediction scraper."""

import time
from typing import Dict, List, Optional, Any
from selenium.webdriver.common.by import By
from .base_scraper import BaseScraper
from utils.logger import get_logger

logger = get_logger(__name__)


class SwissTargetScraper(BaseScraper):
    """Scraper for SwissTargetPrediction."""

    def __init__(self, **kwargs):
        """Initialize SwissTargetPrediction scraper."""
        super().__init__(
            base_url="http://www.swisstargetprediction.ch",
            use_selenium=True,
            **kwargs,
        )

    def predict_targets(
        self, smiles: str, organism: str = "Homo sapiens"
    ) -> List[Dict[str, Any]]:
        """
        Predict targets for a SMILES string.

        Args:
            smiles: SMILES string
            organism: Target organism

        Returns:
            List of target predictions
        """
        try:
            self._init_driver()

            # Navigate to prediction page
            self.driver.get(self.base_url)
            time.sleep(2)

            # Find and fill SMILES input
            smiles_input = self.driver.find_element(By.NAME, "smiles")
            smiles_input.clear()
            smiles_input.send_keys(smiles)

            # Select organism
            organism_select = self.driver.find_element(By.NAME, "organism")
            for option in organism_select.find_elements(By.TAG_NAME, "option"):
                if organism in option.text:
                    option.click()
                    break

            # Submit form
            submit_button = self.driver.find_element(By.NAME, "submit")
            submit_button.click()

            # Wait for results
            logger.info("Waiting for SwissTarget prediction results...")
            time.sleep(5)

            # Wait for results table
            if not self.wait_for_element(By.CLASS_NAME, "table", timeout=60):
                logger.error("Results table not found")
                return []

            # Parse results
            html = self.driver.page_source
            soup = self.parse_html(html)

            targets = []
            results_table = soup.find("table", class_="table")

            if results_table:
                rows = results_table.find_all("tr")[1:]  # Skip header

                for row in rows:
                    cols = row.find_all("td")
                    if len(cols) >= 5:
                        target = {
                            "target_name": cols[0].get_text(strip=True),
                            "uniprot_id": cols[1].get_text(strip=True),
                            "gene_symbol": cols[2].get_text(strip=True),
                            "probability": float(cols[3].get_text(strip=True)),
                            "target_class": cols[4].get_text(strip=True),
                        }
                        targets.append(target)

            logger.info(f"Found {len(targets)} target predictions")
            return targets

        except Exception as e:
            logger.error(f"Failed to predict targets: {e}")
            return []
        finally:
            self.cleanup()

    def scrape(self, smiles: str, organism: str = "Homo sapiens", **kwargs) -> Dict[str, Any]:
        """
        Main scraping method.

        Args:
            smiles: SMILES string
            organism: Target organism
            **kwargs: Additional parameters

        Returns:
            Target predictions
        """
        return {
            "smiles": smiles,
            "organism": organism,
            "predictions": self.predict_targets(smiles, organism),
        }
