"""PharmMapper scraper."""

import time
from typing import Dict, List, Optional, Any
from selenium.webdriver.common.by import By
from .base_scraper import BaseScraper
from utils.logger import get_logger

logger = get_logger(__name__)


class PharmMapperScraper(BaseScraper):
    """Scraper for PharmMapper."""

    def __init__(self, **kwargs):
        """Initialize PharmMapper scraper."""
        super().__init__(
            base_url="http://www.lilab-ecust.cn/pharmmapper",
            use_selenium=True,
            **kwargs,
        )

    def predict_targets(
        self,
        smiles: str,
        max_conformations: int = 10,
        top_n: int = 300,
    ) -> List[Dict[str, Any]]:
        """
        Predict targets using pharmacophore mapping.

        Args:
            smiles: SMILES string
            max_conformations: Maximum number of conformations to generate
            top_n: Number of top targets to return

        Returns:
            List of target predictions
        """
        try:
            self._init_driver()

            # Navigate to PharmMapper
            self.driver.get(self.base_url)
            time.sleep(2)

            # Find SMILES input
            smiles_input = self.driver.find_element(By.ID, "smiles")
            smiles_input.clear()
            smiles_input.send_keys(smiles)

            # Set parameters
            try:
                conformation_input = self.driver.find_element(By.NAME, "num_conf")
                conformation_input.clear()
                conformation_input.send_keys(str(max_conformations))

                topn_input = self.driver.find_element(By.NAME, "topN")
                topn_input.clear()
                topn_input.send_keys(str(top_n))
            except:
                logger.warning("Could not set optional parameters")

            # Submit job
            submit_button = self.driver.find_element(By.ID, "submit")
            submit_button.click()

            logger.info("PharmMapper job submitted, waiting for results...")

            # Wait for results (can take several minutes)
            time.sleep(10)

            # Poll for completion
            max_wait = 300  # 5 minutes
            start_time = time.time()

            while time.time() - start_time < max_wait:
                try:
                    # Check if results are ready
                    if self.wait_for_element(By.CLASS_NAME, "result-table", timeout=10):
                        break
                    time.sleep(10)
                except:
                    time.sleep(10)

            # Parse results
            html = self.driver.page_source
            soup = self.parse_html(html)

            targets = []
            result_table = soup.find("table", class_="result-table")

            if result_table:
                rows = result_table.find_all("tr")[1:]

                for row in rows:
                    cols = row.find_all("td")
                    if len(cols) >= 4:
                        target = {
                            "rank": int(cols[0].get_text(strip=True)),
                            "target_name": cols[1].get_text(strip=True),
                            "pdb_id": cols[2].get_text(strip=True),
                            "fit_score": float(cols[3].get_text(strip=True)),
                        }
                        targets.append(target)

            logger.info(f"Found {len(targets)} target predictions from PharmMapper")
            return targets

        except Exception as e:
            logger.error(f"PharmMapper prediction failed: {e}")
            return []
        finally:
            self.cleanup()

    def scrape(self, smiles: str, **kwargs) -> Dict[str, Any]:
        """
        Main scraping method.

        Args:
            smiles: SMILES string
            **kwargs: Additional parameters

        Returns:
            Target predictions
        """
        max_conformations = kwargs.get("max_conformations", 10)
        top_n = kwargs.get("top_n", 300)

        return {
            "smiles": smiles,
            "predictions": self.predict_targets(smiles, max_conformations, top_n),
        }
