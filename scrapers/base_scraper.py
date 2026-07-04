import pandas as pd
import logging
import requests
from datetime import datetime
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')

class BaseScraper:
    def __init__(self, source_name):
        self.source = source_name
        self.logger = logging.getLogger(source_name)
        self.session = requests.Session()
        self.session.headers.update({
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/122.0.0.0 Safari/537.36",
            "Accept": "application/json, text/plain, */*",
            "Accept-Language": "en-US,en;q=0.9,uz;q=0.8,ru;q=0.7",
            "Accept-Encoding": "gzip, deflate, br",
            "Connection": "keep-alive",
            "Cache-Control": "max-age=0"
        })
        # Rule 6: Retry strategy (3 retries with backoff)
        retries = Retry(total=3, backoff_factor=1, status_forcelist=[429, 500, 502, 503, 504])
        self.session.mount('https://', HTTPAdapter(max_retries=retries))
        
    def fetch_raw(self, url, **kwargs):
        
        try:
            # We set a default timeout of 10s, but kwargs can override it
            kwargs.setdefault('timeout', 10)
            
            response = self.session.get(url, **kwargs)
            response.raise_for_status()
            return response
        except Exception as e:
            self.logger.error(f"Failed to fetch {url}: {e}")
            return None

    def parse(self, raw_data):
        """Must return a standardized DataFrame."""
        raise NotImplementedError("Subclasses must implement parse()")

    def fetch(self):
        """Orchestrates the pipeline."""
        try:
            raw = self.fetch_raw(self.url)
            return self.parse(raw)
        except Exception as e:
            self.logger.error(f"Scraper failed: {str(e)}")
            return pd.DataFrame()