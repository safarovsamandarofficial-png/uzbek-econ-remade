import json
import logging
import re
from datetime import datetime, timezone

import pandas as pd
from bs4 import BeautifulSoup

from base_scraper import BaseScraper

logger = logging.getLogger(__name__)

# One row per (weight row x price column), flattened from the 2D HTML table.
# All values are landed as published; casting, date parsing, currency mapping,
# weight extraction and price-type classification happen downstream in dbt.
COLUMNS = [
    "source", "source_url", "fetched_at",
    "table_date_raw", "page_updated_raw",
    "row_idx", "col_idx",
    "weight_raw", "column_header_raw", "value_raw",
    "raw_json",
]

DATE_RE = re.compile(r"\b\d{2}\.\d{2}\.\d{4}\b")
UPDATED_RE = re.compile(r"update date:[^\n]+", re.IGNORECASE)

# Header rows hold labels only; data rows hold at least one price (5+ digits).
MIN_PRICE_DIGITS = 5


def _text(node):
    return " ".join(node.get_text(" ", strip=True).split())


def _is_header_row(tr):
    cells = tr.find_all(["td", "th"])
    if not cells:
        return False
    if tr.find_parent("thead") is not None:
        return True
    return not any(len(re.sub(r"\D", "", _text(c))) >= MIN_PRICE_DIGITS for c in cells)


def _grid_row(tr, pending):
    """Place one <tr>'s cells into column positions, carrying active rowspans
    forward via `pending` (shared across rows) and expanding colspans."""
    cells = iter(tr.find_all(["td", "th"]))
    values, col = [], 0
    while True:
        if col in pending:
            values.extend([None] * (col - len(values) + 1))
            values[col] = pending[col][0]
            pending[col][1] -= 1
            if pending[col][1] <= 0:
                del pending[col]
            col += 1
            continue
        cell = next(cells, None)
        if cell is None:
            break
        text = _text(cell) or None
        colspan = int(cell.get("colspan", 1) or 1)
        rowspan = int(cell.get("rowspan", 1) or 1)
        for c in range(col, col + colspan):
            values.extend([None] * (c - len(values) + 1))
            values[c] = text
            if rowspan > 1:
                pending[c] = [text, rowspan - 1]
        col += colspan
    return values


def _table_to_grid(table):
    """Return (headers, body): one flattened header label per column
    (e.g. 'Buyback price – packaging intact') and the body rows as lists."""
    trs = table.find_all("tr")
    n_header = 0
    for tr in trs:
        if not _is_header_row(tr):
            break
        n_header += 1

    pending = {}
    header_grid = [_grid_row(tr, pending) for tr in trs[:n_header]]
    pending = {}
    body = [_grid_row(tr, pending) for tr in trs[n_header:]]

    ncols = max([len(r) for r in header_grid + body] + [0])
    header_grid = [r + [None] * (ncols - len(r)) for r in header_grid]
    body = [r + [None] * (ncols - len(r)) for r in body]

    headers = []
    for col in range(ncols):
        parts, prev = [], None
        for row in header_grid:
            text = row[col]
            if text and text != prev:  # collapse rowspan repeats
                parts.append(text)
            prev = text
        headers.append(" – ".join(parts))
    return headers, body


class GoldScraper(BaseScraper):
    def __init__(self):
        super().__init__(source_name="CBU_Gold_Official")
        self.url = "https://cbu.uz/en/banknotes-coins/gold-bars/prices/"

    def parse(self, raw_data):
        fetched_at = datetime.now(timezone.utc)

        if raw_data is None:
            logger.error("%s: fetch returned None; nothing to parse", self.source)
            return pd.DataFrame(columns=COLUMNS)

        soup = BeautifulSoup(raw_data.text, "html.parser")
        table = soup.find("table")
        if table is None:
            logger.error("%s: no table found; page may have changed", self.source)
            return pd.DataFrame(columns=COLUMNS)

        headers, body = _table_to_grid(table)

        # Dates as published: caption above the table, and the "Update date" line.
        date_node = table.find_previous(string=DATE_RE)
        table_date_raw = DATE_RE.search(date_node).group(0) if date_node else None
        updated = UPDATED_RE.search(soup.get_text("\n", strip=True))
        page_updated_raw = " ".join(updated.group(0).split()) if updated else None

        rows = []
        for row_idx, grid_row in enumerate(body):
            if not any(grid_row):
                continue
            # First column is the row label (weight); every other column is a price.
            for col_idx in range(1, len(headers)):
                rows.append({
                    "source": self.source,
                    "source_url": self.url,
                    "fetched_at": fetched_at,
                    "table_date_raw": table_date_raw,
                    "page_updated_raw": page_updated_raw,
                    "row_idx": row_idx,
                    "col_idx": col_idx,
                    "weight_raw": grid_row[0],
                    "column_header_raw": headers[col_idx],
                    "value_raw": grid_row[col_idx],
                    # Full original row, so nothing is lost if the shape changes.
                    "raw_json": json.dumps(
                        {"headers": headers, "row": grid_row}, ensure_ascii=False
                    ),
                })

        logger.info("%s: landed %d rows", self.source, len(rows))
        return pd.DataFrame(rows, columns=COLUMNS)


def fetch():
    return GoldScraper().fetch()


if __name__ == "__main__":
    df = fetch()
    df.to_csv('gold.csv')