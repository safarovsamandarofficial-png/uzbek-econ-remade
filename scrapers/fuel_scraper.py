import pandas as pd
from datetime import datetime
from bs4 import BeautifulSoup
from base_scraper import BaseScraper

class FuelScraper(BaseScraper):
    def __init__(self):
        super().__init__(source_name="Fuel_Autostrada")
        self.url = "https://www.autostrada.uz/benzin/"
        self.session.headers.update({
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/122.0.0.0"
        })

    def parse(self, response):
        soup = BeautifulSoup(response.text, 'html.parser')
        results = []

        table = soup.find('table')
        if not table:
            self.logger.error("Fuel table not found. Structure might have changed.")
            return pd.DataFrame()

        rows = table.find_all('tr')
        for row in rows:
            cells = row.find_all(['td', 'th'])
            if len(cells) < 2:
                continue

            raw_label = cells[0].get_text(" ", strip=True)
            raw_value = cells[1].get_text(strip=True)

            results.append({
                "raw_label": raw_label,
                "raw_value": raw_value,
                "source": self.source,
                "fetched_at": datetime.now()
            })

        return pd.DataFrame(results)

def fetch():
    return FuelScraper().fetch()