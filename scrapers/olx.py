#!/usr/bin/env python3
"""
OLX.uz apartment-sale listings scraper (RAW EXTRACTION ONLY).

Scrapes: https://www.olx.uz/nedvizhimost/kvartiry/prodazha/tashkent/
(apartments for sale in Tashkent), and any similar OLX.uz category/city URL.

This version deliberately does NO cleaning/normalization of the scraped
fields (no numeric price parsing, no currency splitting, no location/date
splitting, no float conversion of area, etc.). Every field is stored exactly
as it appears in the HTML (whitespace-collapsed only). All cleaning and
normalization is expected to happen downstream in dbt.

Usage:
    python olx_scraper.py
    python olx_scraper.py --url "https://www.olx.uz/nedvizhimost/kvartiry/prodazha/tashkent/" --pages 5 --out listings.csv
    python olx_scraper.py --pages 3 --delay 2 --out listings.json --format json

Notes:
    - OLX.uz renders listing cards server-side (in the raw HTML), so no
      headless browser is needed -- plain requests + BeautifulSoup works.
    - OLX (and other OLX-group sites) frequently rebuild their frontend, which
      can change CSS class names / DOM structure. This script therefore tries
      several selector strategies (data-cy attributes, common class name
      patterns, and a link-based fallback) so it keeps working even if one
      approach breaks. If OLX changes their markup again and this stops
      working, run with --debug to dump the first raw card's HTML and adjust
      the `parse_card` function.
"""

import argparse
import csv
import json
import sys
import time
from dataclasses import dataclass, asdict
from typing import List, Optional

import requests
from bs4 import BeautifulSoup

DEFAULT_URL = "https://www.olx.uz/nedvizhimost/kvartiry/prodazha/tashkent/"

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36"
    ),
    "Accept-Language": "ru-RU,ru;q=0.9,en-US;q=0.8,en;q=0.7",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8",
}


@dataclass
class Listing:
    """
    Raw fields only, exactly as scraped (whitespace-collapsed, untyped).
    No parsing/splitting/casting is done here -- that belongs in dbt.
    """
    title_raw: Optional[str]
    price_raw: Optional[str]
    location_date_raw: Optional[str]
    area_raw: Optional[str]
    promoted_raw: Optional[str]
    url: Optional[str]
    card_text_raw: str  # full concatenated text of the card, for downstream re-parsing if needed


def get_soup(url: str, session: requests.Session) -> BeautifulSoup:
    resp = session.get(url, headers=HEADERS, timeout=20)
    resp.raise_for_status()
    return BeautifulSoup(resp.text, "lxml")


def find_cards(soup: BeautifulSoup):
    """
    Try several strategies to locate individual listing cards, since OLX's
    exact markup/class names can change between deployments.
    """
    # Strategy 1: OLX-group sites commonly tag cards with data-cy="l-card"
    cards = soup.select('div[data-cy="l-card"]')
    if cards:
        return cards

    # Strategy 2: data-testid variants used on some OLX-group sites
    cards = soup.select('[data-testid="l-card"], [data-testid="listing-card"]')
    if cards:
        return cards

    # Strategy 3: fall back to anchors that link to individual ad pages
    # (OLX ad URLs contain "/d/obyavlenie/" or end in "-ID<code>.html")
    ad_links = soup.select('a[href*="/d/obyavlenie/"]')
    if ad_links:
        # de-duplicate while keeping order, and use the closest ancestor
        # <div>/<li> that looks like a card container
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


def parse_card(card, base_url: str) -> Optional[Listing]:
    """
    Extract each field's raw text exactly as rendered -- no cleaning,
    no type casting, no splitting apart of combined fields. Downstream
    dbt models are expected to parse price_raw into numeric+currency,
    location_date_raw into location+date, area_raw into a float, etc.
    """
    card_text_raw = card.get_text(" ", strip=True)

    # --- Link ---
    link_tag = card.select_one('a[href*="/d/obyavlenie/"]') or card.find("a", href=True)
    url = None
    if link_tag and link_tag.get("href"):
        href = link_tag["href"]
        url = href if href.startswith("http") else f"https://www.olx.uz{href}"

    # --- Title (raw) ---
    title_tag = (
        card.select_one('[data-cy="ad-card-title"]')
        or card.select_one("h4")
        or card.select_one("h6")
        or link_tag
    )
    title_raw = title_tag.get_text(" ", strip=True) if title_tag else None
    if not title_raw:
        return None

    # --- Price (raw string, untouched) ---
    price_tag = card.select_one('[data-testid="ad-price"]')
    price_raw = price_tag.get_text(" ", strip=True) if price_tag else None
    if price_raw is None:
        # fallback: first <p> that looks price-ish, kept as raw text
        for p in card.find_all("p"):
            candidate = p.get_text(" ", strip=True)
            if "сум" in candidate.lower() or "у.е" in candidate.lower() or "$" in candidate:
                price_raw = candidate
                break

    # --- Location + date, kept as one combined raw string ---
    # OLX renders this as a single element, e.g. "Ташкент, Мирзо-Улугбекский район - Сегодня в 10:58"
    loc_tag = card.select_one('[data-testid="location-date"]')
    location_date_raw = loc_tag.get_text(" ", strip=True) if loc_tag else None

    # --- Area (raw string, e.g. "72 m²" / "104.40 m²") ---
    area_tag = card.select_one('[data-testid="area"]')
    area_raw = area_tag.get_text(" ", strip=True) if area_tag else None

    # --- Promoted / featured badge (raw text of the badge, if present) ---
    promoted_tag = card.select_one('[data-testid="adCard-featured"]')
    promoted_raw = promoted_tag.get_text(" ", strip=True) if promoted_tag else None

    return Listing(
        title_raw=title_raw,
        price_raw=price_raw,
        location_date_raw=location_date_raw,
        area_raw=area_raw,
        promoted_raw=promoted_raw,
        url=url,
        card_text_raw=card_text_raw,
    )


def scrape(base_url: str, pages: int, delay: float, debug: bool = False) -> List[Listing]:
    session = requests.Session()
    all_listings: List[Listing] = []
    seen_urls = set()

    for page in range(1, pages + 1):
        page_url = base_url if page == 1 else f"{base_url.rstrip('/')}/?page={page}"
        print(f"[+] Fetching page {page}: {page_url}", file=sys.stderr)

        try:
            soup = get_soup(page_url, session)
        except requests.RequestException as e:
            print(f"[!] Failed to fetch page {page}: {e}", file=sys.stderr)
            break

        cards = find_cards(soup)
        if debug:
            print(f"[debug] Found {len(cards)} raw card elements on page {page}", file=sys.stderr)
            if cards:
                print("[debug] First card HTML snippet:\n", str(cards[0])[:1500], file=sys.stderr)

        if not cards:
            print(f"[!] No listing cards found on page {page}. Stopping "
                  f"(site markup may have changed -- rerun with --debug).", file=sys.stderr)
            break

        page_count = 0
        for card in cards:
            listing = parse_card(card, base_url)
            if listing is None or not listing.url:
                continue
            if listing.url in seen_urls:
                continue
            seen_urls.add(listing.url)
            all_listings.append(listing)
            page_count += 1

        print(f"    -> parsed {page_count} listings", file=sys.stderr)

        if page < pages:
            time.sleep(delay)

    return all_listings


def save_csv(listings: List[Listing], path: str):
    fields = ["title_raw", "price_raw", "location_date_raw", "area_raw",
              "promoted_raw", "url", "card_text_raw"]
    with open(path, "w", newline="", encoding="utf-8-sig") as f:
        writer = csv.DictWriter(f, fieldnames=fields)
        writer.writeheader()
        for l in listings:
            writer.writerow(asdict(l))


def save_json(listings: List[Listing], path: str):
    with open(path, "w", encoding="utf-8") as f:
        json.dump([asdict(l) for l in listings], f, ensure_ascii=False, indent=2)


def main():
    parser = argparse.ArgumentParser(description="Scrape OLX.uz apartment-sale listings.")
    parser.add_argument("--url", default=DEFAULT_URL, help="OLX.uz listings category URL to scrape.")
    parser.add_argument("--pages", type=int, default=3, help="Number of listing pages to scrape.")
    parser.add_argument("--delay", type=float, default=1.5, help="Delay in seconds between page requests.")
    parser.add_argument("--out", default="olx_listings.csv", help="Output file path.")
    parser.add_argument("--format", choices=["csv", "json"], default=None,
                         help="Output format (inferred from --out extension if omitted).")
    parser.add_argument("--debug", action="store_true", help="Print debug info about card detection.")
    args = parser.parse_args()

    fmt = args.format or ("json" if args.out.lower().endswith(".json") else "csv")

    listings = scrape(args.url, args.pages, args.delay, debug=args.debug)

    if not listings:
        print("[!] No listings scraped. Nothing to save.", file=sys.stderr)
        sys.exit(1)

    if fmt == "json":
        save_json(listings, args.out)
    else:
        save_csv(listings, args.out)

    print(f"[✓] Saved {len(listings)} listings to {args.out}", file=sys.stderr)


if __name__ == "__main__":
    main()
