from base_scraper import BaseScraper
import pandas as pd
from datetime import datetime

class CBUScraper(BaseScraper):
    def __init__(self):
        super().__init__(source_name="CBU_Official")
        self.url = "https://cbu.uz/uz/arkhiv-kursov-valyut/json/"

    def parse(self, raw_data):
        json_data = raw_data.json()
        rows = []

        for item in json_data:
            rows.append({
                "raw_label": f"{item.get('Ccy', '')} | {item.get('Date', '')}",
                "raw_value": str(item.get("Rate")) if item.get("Rate") is not None else "",
                "source": self.source,
                "fetched_at": datetime.now()
            })
        return pd.DataFrame(rows)

def fetch():
    return CBUScraper().fetch()

if __name__ == "__main__":
    df = fetch()