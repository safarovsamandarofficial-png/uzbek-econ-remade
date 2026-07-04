"""
OLX.uz apartment-sale listings scraper (RAW EXTRACTION ONLY).

Scrapes apartment-for-sale listings in Tashkent (or any similar OLX.uz
category/city URL). Fields are stored exactly as rendered in the HTML
(whitespace-collapsed only); cleaning and normalization belong in dbt.
"""

import time
import pandas as pd
from datetime import datetime
from typing import Optional

from bs4 import BeautifulSoup

from base_scraper import BaseScraper

DEFAULT_URL = "https://www.olx.uz/nedvizhimost/kvartiry/prodazha/tashkent/"


class OlxScraper(BaseScraper):
    def __init__(
        self,
        source_name="OLX_Apartments_Tashkent",
        url=DEFAULT_URL,
        pages=3,
        delay=1.5,
        debug=False,
    ):
        super().__init__(source_name)
        self.url = url
        self.pages = pages
        self.delay = delay
        self.debug = debug
        self.session.headers.update({
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8",
            "Accept-Language": "ru-RU,ru;q=0.9,en-US;q=0.8,en;q=0.7",
        })

    def _find_cards(self, soup: BeautifulSoup):
        cards = soup.select('div[data-cy="l-card"]')
        if cards:
            return cards

        cards = soup.select('[data-testid="l-card"], [data-testid="listing-card"]')
        if cards:
            return cards

        ad_links = soup.select('a[href*="/d/obyavlenie/"]')
        if ad_links:
            seen = set()
            cards = []
            for a in ad_links:
                href = a.get("href")
                if href in seen:
                    continue
                seen.add(href)
                container = a.find_parent(["div", "li", "article"]) or a
                cards.append(container)
            return cards

        return []

    def _parse_card(self, card, base_url: str) -> Optional[dict]:
        card_text_raw = card.get_text(" ", strip=True)

        link_tag = card.select_one('a[href*="/d/obyavlenie/"]') or card.find("a", href=True)
        url = None
        if link_tag and link_tag.get("href"):
            href = link_tag["href"]
            url = href if href.startswith("http") else f"https://www.olx.uz{href}"

        title_tag = (
            card.select_one('[data-cy="ad-card-title"]')
            or card.select_one("h4")
            or card.select_one("h6")
            or link_tag
        )
        title_raw = title_tag.get_text(" ", strip=True) if title_tag else None
        if not title_raw:
            return None

        price_tag = card.select_one('[data-testid="ad-price"]')
        price_raw = price_tag.get_text(" ", strip=True) if price_tag else None
        if price_raw is None:
            for p in card.find_all("p"):
                candidate = p.get_text(" ", strip=True)
                if "сум" in candidate.lower() or "у.е" in candidate.lower() or "$" in candidate:
                    price_raw = candidate
                    break

        loc_tag = card.select_one('[data-testid="location-date"]')
        location_date_raw = loc_tag.get_text(" ", strip=True) if loc_tag else None

        area_tag = card.select_one('[data-testid="area"]')
        area_raw = area_tag.get_text(" ", strip=True) if area_tag else None

        promoted_tag = card.select_one('[data-testid="adCard-featured"]')
        promoted_raw = promoted_tag.get_text(" ", strip=True) if promoted_tag else None

        return {
            "title_raw": title_raw,
            "price_raw": price_raw,
            "location_date_raw": location_date_raw,
            "area_raw": area_raw,
            "promoted_raw": promoted_raw,
            "url": url,
            "card_text_raw": card_text_raw,
        }

    def parse(self, raw_data):
        if raw_data is None:
            self.logger.error("parse() received no response.")
            return pd.DataFrame()

        try:
            soup = BeautifulSoup(raw_data.text, "lxml")
            cards = self._find_cards(soup)

            if self.debug:
                self.logger.debug(f"Found {len(cards)} raw card elements")
                if cards:
                    self.logger.debug("First card HTML snippet: %s", str(cards[0])[:1500])

            results = []
            for card in cards:
                listing = self._parse_card(card, self.url)
                if listing is None or not listing.get("url"):
                    continue
                results.append(listing)

            return pd.DataFrame(results)

        except Exception as e:
            self.logger.error(f"Parse failed: {e}")
            return pd.DataFrame()

    def fetch(self):
        """Orchestrates multi-page scraping: fetch each page, parse, dedupe."""
        try:
            all_listings = []
            seen_urls = set()
            fetched_at = datetime.now()

            for page in range(1, self.pages + 1):
                page_url = self.url if page == 1 else f"{self.url.rstrip('/')}/?page={page}"
                self.logger.info(f"Fetching page {page}: {page_url}")

                raw = self.fetch_raw(page_url, timeout=20)
                if raw is None:
                    self.logger.error(f"Failed to fetch page {page}. Stopping.")
                    break

                page_df = self.parse(raw)
                if page_df.empty:
                    self.logger.warning(
                        f"No listing cards found on page {page}. "
                        "Site markup may have changed."
                    )
                    break

                page_count = 0
                for _, row in page_df.iterrows():
                    url = row.get("url")
                    if not url or url in seen_urls:
                        continue
                    seen_urls.add(url)
                    listing = row.to_dict()
                    listing["source"] = self.source
                    listing["fetched_at"] = fetched_at
                    all_listings.append(listing)
                    page_count += 1

                self.logger.info(f"Parsed {page_count} listings from page {page}")

                if page < self.pages:
                    time.sleep(self.delay)

            return pd.DataFrame(all_listings)

        except Exception as e:
            self.logger.error(f"Scraper failed: {str(e)}")
            return pd.DataFrame()


def fetch():
    return OlxScraper().fetch()
