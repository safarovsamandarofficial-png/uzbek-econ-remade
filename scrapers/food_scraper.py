import pandas as pd
from datetime import datetime
from bs4 import BeautifulSoup
from base_scraper import BaseScraper

class FoodScraper(BaseScraper):
    def __init__(self):
        super().__init__(source_name="Food_Korzinka")
        # Catalog URL - focusing on basic groceries
        self.url = "https://korzinka.uz/uz/catalog/bakaleja"
        self.headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/122.0.0.0"
        }

    def parse(self, response):
        soup = BeautifulSoup(response.text, 'html.parser')
        results = []
        
        # Keywords we are looking for in the product titles
        targets = {
            "Sugar": ["shakar", "сахар"],
            "Flour": ["un", "мука"],
            "Bread": ["buxanka", "non", "хлеб"]
        }

        # Korzinka usually wraps products in a div with a specific class
        # Note: Classes change, so we look for 'product-card' patterns
        items = soup.find_all('div', class_=lambda x: x and 'product-card' in x)
        
        found_types = set()

        for item in items:
            try:
                title_elem = item.find(class_=lambda x: x and 'title' in x)
                price_elem = item.find(class_=lambda x: x and 'price' in x)
                
                if not title_elem or not price_elem:
                    continue
                
                title = title_elem.get_text().strip().lower()
                price_text = price_elem.get_text().strip().replace(' ', '').replace('сум', '')
                price = float(''.join(filter(str.isdigit, price_text)))

                for category, keywords in targets.items():
                    # Only take the first match for each category to keep it simple
                    if any(key in title for key in keywords) and category not in found_types:
                        results.append({
                            "currency": "UZS",
                            "rate_type": f"Food_{category}",
                            "value": price,
                            "unit": "kg" if category != "Bread" else "piece",
                            "date": datetime.now().strftime("%Y-%m-%d"),
                            "source": self.source,
                            "fetched_at": datetime.now().strftime("%H:%M:%S")
                        })
                        found_types.add(category)
            except Exception:
                continue

        return pd.DataFrame(results)

def fetch():
    return FoodScraper().fetch()