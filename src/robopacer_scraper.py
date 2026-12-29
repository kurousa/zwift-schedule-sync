"""Scraper for fetching Zwift RoboPacer schedule page from ZwiftInsider."""

import logging
from typing import List, Optional
import requests

from .models import ROBOPACER_SCHEDULE_URL, RoboPacerEvent
from .robopacer_parser import parse_robopacer_html
from .scraper import USER_AGENT

logger = logging.getLogger(__name__)


class RoboPacerScraper:
    """Fetches and parses the RoboPacer route schedule from ZwiftInsider."""

    def __init__(self, session: Optional[requests.Session] = None):
        self.session = session or requests.Session()
        self.session.headers.update({
            "User-Agent": USER_AGENT,
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
            "Accept-Language": "en-US,en;q=0.9,ja;q=0.8",
        })

    def fetch_page(self, url: str = ROBOPACER_SCHEDULE_URL) -> str:
        """Fetches the RoboPacer schedule page HTML."""
        logger.info(f"Fetching URL: {url}")
        resp = self.session.get(url, timeout=30)
        resp.raise_for_status()
        return resp.text

    def fetch_schedule(self, url: str = ROBOPACER_SCHEDULE_URL) -> List[RoboPacerEvent]:
        """Fetches and parses the RoboPacer route rotation schedule."""
        html = self.fetch_page(url)
        events = parse_robopacer_html(html)
        logger.info(f"Parsed {len(events)} RoboPacer events from {url}")
        return events
