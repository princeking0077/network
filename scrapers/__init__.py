"""Web scrapers for Network Pharmacology Platform."""

from .base_scraper import BaseScraper
from .tcmsp import TCMSPScraper
from .swiss_target import SwissTargetScraper
from .pharmmapper import PharmMapperScraper
from .targetnet import TargetNetScraper
from .genecards import GeneCardsScraper

__all__ = [
    "BaseScraper",
    "TCMSPScraper",
    "SwissTargetScraper",
    "PharmMapperScraper",
    "TargetNetScraper",
    "GeneCardsScraper",
]
