"""Base scraper for web scraping."""

import time
from typing import Any, Dict, List, Optional
from abc import ABC, abstractmethod

import requests
from bs4 import BeautifulSoup
from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException, WebDriverException

from utils.logger import get_logger

logger = get_logger(__name__)


class BaseScraper(ABC):
    """Base class for web scrapers."""

    def __init__(
        self,
        base_url: str,
        use_selenium: bool = False,
        headless: bool = True,
        timeout: int = 30,
        delay: int = 2,
    ):
        """
        Initialize base scraper.

        Args:
            base_url: Base URL for the website
            use_selenium: Whether to use Selenium for JavaScript rendering
            headless: Run browser in headless mode
            timeout: Page load timeout in seconds
            delay: Delay between requests in seconds
        """
        self.base_url = base_url.rstrip("/")
        self.use_selenium = use_selenium
        self.headless = headless
        self.timeout = timeout
        self.delay = delay

        # Session for requests
        self.session = requests.Session()
        self.session.headers.update({
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36"
        })

        # Selenium driver (initialized on demand)
        self.driver = None

    def _init_driver(self):
        """Initialize Selenium WebDriver."""
        if self.driver is not None:
            return

        try:
            options = Options()
            if self.headless:
                options.add_argument("--headless")
            options.add_argument("--no-sandbox")
            options.add_argument("--disable-dev-shm-usage")
            options.add_argument("--disable-gpu")
            options.add_argument(f"user-agent={self.session.headers['User-Agent']}")

            self.driver = webdriver.Chrome(options=options)
            self.driver.set_page_load_timeout(self.timeout)
            logger.info("Selenium WebDriver initialized")
        except WebDriverException as e:
            logger.error(f"Failed to initialize WebDriver: {e}")
            raise

    def _close_driver(self):
        """Close Selenium WebDriver."""
        if self.driver:
            self.driver.quit()
            self.driver = None
            logger.info("Selenium WebDriver closed")

    def get_page(self, url: str) -> Optional[str]:
        """
        Get page content using requests.

        Args:
            url: URL to fetch

        Returns:
            Page HTML or None
        """
        time.sleep(self.delay)

        try:
            response = self.session.get(url, timeout=self.timeout)
            response.raise_for_status()
            return response.text
        except requests.exceptions.RequestException as e:
            logger.error(f"Failed to get page {url}: {e}")
            return None

    def get_page_selenium(self, url: str) -> Optional[str]:
        """
        Get page content using Selenium.

        Args:
            url: URL to fetch

        Returns:
            Page HTML or None
        """
        time.sleep(self.delay)

        try:
            if self.driver is None:
                self._init_driver()

            self.driver.get(url)

            # Wait for page to load
            WebDriverWait(self.driver, self.timeout).until(
                lambda d: d.execute_script("return document.readyState") == "complete"
            )

            return self.driver.page_source
        except (TimeoutException, WebDriverException) as e:
            logger.error(f"Failed to get page with Selenium {url}: {e}")
            return None

    def parse_html(self, html: str) -> BeautifulSoup:
        """
        Parse HTML content.

        Args:
            html: HTML string

        Returns:
            BeautifulSoup object
        """
        return BeautifulSoup(html, "lxml")

    def post_form(
        self, url: str, data: Dict[str, Any], files: Optional[Dict[str, Any]] = None
    ) -> Optional[str]:
        """
        Submit a form using POST.

        Args:
            url: URL to submit to
            data: Form data
            files: Files to upload

        Returns:
            Response HTML or None
        """
        time.sleep(self.delay)

        try:
            response = self.session.post(
                url, data=data, files=files, timeout=self.timeout
            )
            response.raise_for_status()
            return response.text
        except requests.exceptions.RequestException as e:
            logger.error(f"Failed to post form to {url}: {e}")
            return None

    def wait_for_element(
        self, by: By, value: str, timeout: Optional[int] = None
    ) -> bool:
        """
        Wait for an element to appear (Selenium only).

        Args:
            by: Locator strategy (By.ID, By.CLASS_NAME, etc.)
            value: Locator value
            timeout: Wait timeout (uses default if None)

        Returns:
            True if element found, False otherwise
        """
        if self.driver is None:
            return False

        timeout = timeout or self.timeout

        try:
            WebDriverWait(self.driver, timeout).until(
                EC.presence_of_element_located((by, value))
            )
            return True
        except TimeoutException:
            return False

    @abstractmethod
    def scrape(self, **kwargs) -> Any:
        """
        Main scraping method to be implemented by subclasses.

        Args:
            **kwargs: Parameters for scraping

        Returns:
            Scraped data
        """
        pass

    def cleanup(self):
        """Cleanup resources."""
        self._close_driver()
        self.session.close()

    def __enter__(self):
        """Context manager entry."""
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        """Context manager exit."""
        self.cleanup()
