"""TargetNet scraper."""

import time
from typing import Dict, List, Optional, Any
from selenium.webdriver.common.by import By
from .base_scraper import BaseScraper
from utils.logger import get_logger

logger = get_logger(__name__)


class TargetNetScraper(BaseScraper):
    """Scraper for TargetNet."""

    def __init__(self, **kwargs):
        """Initialize TargetNet scraper."""
        super().__init__(
            base_url="http://targetnet.scbdd.com",
            use_selenium=True,
            **kwargs,
        )

    def predict_targets(self, smiles: str, top_k: int = 20) -> List[Dict[str, Any]]:
        """
        Predict targets for a compound.

        Args:
            smiles: SMILES string
            top_k: Number of top predictions to return

        Returns:
            List of target predictions
        """
        try:
            self._init_driver()

            # Navigate to TargetNet
            predict_url = f"{self.base_url}/home/prediction"
            self.driver.get(predict_url)
            time.sleep(2)

            # Find and fill SMILES input
            smiles_input = self.driver.find_element(By.ID, "smiles")
            smiles_input.clear()
            smiles_input.send_keys(smiles)

            # Submit prediction
            submit_button = self.driver.find_element(By.ID, "submit-btn")
            submit_button.click()

            logger.info("TargetNet prediction submitted, waiting for results...")

            # Wait for results
            time.sleep(5)

            if not self.wait_for_element(By.ID, "result-table", timeout=60):
                logger.error("Results not found")
                return []

            # Parse results
            html = self.driver.page_source
            soup = self.parse_html(html)

            targets = []
            result_table = soup.find("table", id="result-table")

            if result_table:
                rows = result_table.find_all("tr")[1:]  # Skip header

                for row in rows[:top_k]:
                    cols = row.find_all("td")
                    if len(cols) >= 4:
                        target = {
                            "rank": int(cols[0].get_text(strip=True)),
                            "gene_symbol": cols[1].get_text(strip=True),
                            "protein_name": cols[2].get_text(strip=True),
                            "probability": float(cols[3].get_text(strip=True)),
                        }
                        targets.append(target)

            logger.info(f"Found {len(targets)} target predictions from TargetNet")
            return targets

        except Exception as e:
            logger.error(f"TargetNet prediction failed: {e}")
            return []
        finally:
            self.cleanup()

    def scrape(self, smiles: str, top_k: int = 20, **kwargs) -> Dict[str, Any]:
        """
        Main scraping method.

        Args:
            smiles: SMILES string
            top_k: Number of top predictions
            **kwargs: Additional parameters

        Returns:
            Target predictions
        """
        return {
            "smiles": smiles,
            "predictions": self.predict_targets(smiles, top_k),
        }
