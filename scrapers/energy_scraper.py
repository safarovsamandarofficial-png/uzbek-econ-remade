import pandas as pd
from datetime import datetime
from bs4 import BeautifulSoup
from base_scraper import BaseScraper

class EnergyScraper(BaseScraper):
    def __init__(self):
        super().__init__(source_name="Energy_Tariff_Official")
        self.url = "https://www.goldenpages.uz/en/komunal-tarifi/"

    def parse(self, response):
        soup = BeautifulSoup(response.text, 'html.parser')
        results = []
        tables = soup.find_all('table')

        for table in tables:
            rows = table.find_all('tr')
            for row in rows:
                cells = row.find_all(['td', 'th'])
                if len(cells) < 2:
                    continue
                
                # We just take exactly what is on the screen. 
                # No complex maps or 'if' statements here.
                raw_label = cells[0].get_text(" ", strip=True)
                raw_value = cells[1].get_text(strip=True)

                results.append({
                    "raw_label": raw_label,
                    "raw_value": raw_value,
                    "source": self.source,
                    "fetched_at": datetime.now() # Let Postgres handle formatting later
                })

        return pd.DataFrame(results)

def fetch():
    return EnergyScraper().fetch()