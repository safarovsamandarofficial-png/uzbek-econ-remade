import json
import logging
from datetime import datetime, timezone

import pandas as pd

from base_scraper import BaseScraper

logger = logging.getLogger(__name__)

# Fields exactly as published by the CBU endpoint.
API_FIELDS = [
    "id", "Code", "Ccy",
    "CcyNm_RU", "CcyNm_UZ", "CcyNm_UZC", "CcyNm_EN",
    "Nominal", "Rate", "Diff", "Date",
]

COLUMNS = ["source", "source_url", "fetched_at", *API_FIELDS, "raw_json"]


class CBUScraper(BaseScraper):
    def __init__(self):
        super().__init__(source_name="CBU_Official")
        self.url = "https://cbu.uz/uz/arkhiv-kursov-valyut/json/"

    def parse(self, raw_data):
        fetched_at = datetime.now(timezone.utc)

        if raw_data is None:
            logger.error("%s: fetch returned None; nothing to parse", self.source)
            return pd.DataFrame(columns=COLUMNS)

        try:
            json_data = raw_data.json()
        except ValueError:
            logger.exception("%s: response was not valid JSON", self.source)
            return pd.DataFrame(columns=COLUMNS)

        if not isinstance(json_data, list):
            logger.error(
                "%s: expected a list, got %s", self.source, type(json_data).__name__
            )
            return pd.DataFrame(columns=COLUMNS)

        rows = []
        for item in json_data:
            record = item if isinstance(item, dict) else {}
            row = {
                "source": self.source,
                "source_url": self.url,
                "fetched_at": fetched_at,
            }
            # Land values as published; no trimming, casting or renaming.
            for field in API_FIELDS:
                value = record.get(field)
                row[field] = None if value is None else str(value)
            # Full original item, so nothing is lost even if the shape changes.
            row["raw_json"] = json.dumps(item, ensure_ascii=False)
            rows.append(row)

        logger.info("%s: landed %d rows", self.source, len(rows))
        return pd.DataFrame(rows, columns=COLUMNS)


def fetch():
    return CBUScraper().fetch()


if __name__ == "__main__":
    df = fetch()
    df.to_csv('cbu.csv')