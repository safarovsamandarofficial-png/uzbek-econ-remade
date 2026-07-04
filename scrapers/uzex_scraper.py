import pandas as pd
import io
import pdfplumber
from datetime import datetime
from scraping.base_scraper import BaseScraper 
from urllib.parse import urljoin
from bs4 import BeautifulSoup

class UzexScraper(BaseScraper):
    def __init__(self):
        super().__init__("UZEX_Weekly_PDF")
        self.url = "https://uzex.uz/ru/pages/weekly-quotes"

    def parse(self, response):
        soup = BeautifulSoup(response.text, 'html.parser')

        pdf_url = None
        for link in soup.find_all('a', href=True):
            if '.pdf' in link['href']:
                pdf_url = urljoin(self.url, link['href'])
                break

        if not pdf_url:
            self.logger.error("No PDF link found on UZEX weekly quotes page.")
            return pd.DataFrame()

        pdf_res = self.session.get(pdf_url)
        results = []

        with pdfplumber.open(io.BytesIO(pdf_res.content)) as pdf:
            for page in pdf.pages:
                table = page.extract_table()
                if not table:
                    continue
                for row in table:
                    if not row or len(row) < 2:
                        continue

                    raw_label = str(row[0]).strip() if row[0] else ""
                    raw_value = str(row[1]).strip() if row[1] else ""
                    if not raw_label and not raw_value:
                        continue

                    results.append({
                        "raw_label": raw_label,
                        "raw_value": raw_value,
                        "source": self.source,
                        "fetched_at": datetime.now()
                    })

        return pd.DataFrame(results)

def fetch():
    return UzexScraper().fetch()