import logging
import requests
import pandas as pd
import json
import re
from datetime import datetime
from requests.adapters import HTTPAdapter, Retry
from bs4 import BeautifulSoup

from base_scraper import BaseScraper
# BaseScraper is assumed to be defined exactly as you shared

class InflationScraper(BaseScraper):
    def __init__(self, source_name="StatUz_CPI", url="https://stat.uz/en/official-statistics/prices-and-indexes"):
        super().__init__(source_name)
        self.url = url  # entry page for CPI JSON discovery
    
    def _discover_json_url(self):
        response = self.fetch_raw(self.url)
        if response is None:
            self.logger.error("Failed to load CPI page for JSON discovery. (response is None)")
            return None

        soup = BeautifulSoup(response.content, 'html.parser')

        target_row = None
        for row in soup.find_all(['div', 'tr', 'a']):
            text = row.get_text(" ", strip=True).lower()
            if "consumer price index" in text and "compared to last month" in text:
                target_row = row
                break

        if not target_row:
            self.logger.error("Could not locate CPI row containing JSON link.")
            return None

        api_link = target_row.find('a', string=re.compile(r'JSON \(API\)', re.I))

        if api_link and api_link.get('href'):
            href = api_link['href']
            full_url = href if href.startswith('http') else f"https://stat.uz{href}"
            self.logger.info(f"🎯 Dynamic URL Discovered: {full_url}")
            return full_url

        self.logger.error("Could not find JSON API link for CPI on the page.")
        return None

    def parse(self, raw_data):
        results = []

        try:
            if hasattr(raw_data, "text"):
                jdata = raw_data.json()
            else:
                self.logger.error("parse() expected a Response object, got something else.")
                return pd.DataFrame()

            data_block = None
            if isinstance(jdata, list):
                for item in jdata:
                    if "data" in item:
                        data_block = item["data"]
                        break
            elif isinstance(jdata, dict) and "data" in jdata:
                data_block = jdata["data"]

            if data_block is None:
                self.logger.error("No 'data' block found in CPI JSON")
                return pd.DataFrame()

            for row in data_block:
                label = row.get("Klassifikator") or row.get("Klassifikator_en") or ""
                for k, v in row.items():
                    if k.startswith("20"):
                        results.append({
                            "raw_label": f"{label} | {k}",
                            "raw_value": str(v) if v is not None else "",
                            "source": self.source,
                            "fetched_at": datetime.now()
                        })

            df = pd.DataFrame(results)
            return df

        except Exception as e:
            self.logger.error(f"Parse failed: {e}")
            return pd.DataFrame()

    def fetch(self):
        """Orchestrates the pipeline: discover JSON URL, fetch, parse."""
        try:
            json_url = self._discover_json_url()
            if not json_url:
                self.logger.error("Failed to discover JSON URL for CPI. Aborting fetch.")
                return pd.DataFrame()

            raw = self.fetch_raw(json_url)
            if raw is None:
                self.logger.error("Failed to fetch CPI JSON file.")
                return pd.DataFrame()

            return self.parse(raw)

        except Exception as e:
            self.logger.error(f"Scraper failed: {str(e)}")
            return pd.DataFrame()

def fetch():
    scraper = InflationScraper()
    return scraper.fetch()