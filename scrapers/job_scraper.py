import pandas as pd
from datetime import datetime
from base_scraper import BaseScraper


class JobScraper(BaseScraper):
    def __init__(self):
        super().__init__(source_name="HH_UZ_API")
        # Area 97 is the API code for Uzbekistan
        self.base_url = "https://api.hh.ru/vacancies"
        self.params = {"area": 97, "per_page": 0} # per_page=0 as we only need the 'found' count
        
        self.sectors = {
            "Total_Market": None,
            "IT_Sector": 1,
            "Finance_Sector": 2,
            "Sales_Sector": 17,
            "Energy_Sector": 11
        }

    def parse(self, response):
        if response is None:
            return None
        try:
            data = response.json()
            return data
        except Exception as e:
            self.logger.error(f"API JSON error: {e}")
            return None

    def fetch(self):
        results = []

        for label, spec_id in self.sectors.items():
            current_params = self.params.copy()

            if spec_id:
                current_params["professional_role"] = spec_id

            response = self.fetch_raw(self.base_url, params=current_params)
            data = self.parse(response)
            if not data:
                continue

            raw_value = data.get("found")
            results.append({
                "raw_label": label,
                "raw_value": str(raw_value) if raw_value is not None else "",
                "source": self.source,
                "fetched_at": datetime.now()
            })

        return pd.DataFrame(results)

def fetch():
    return JobScraper().fetch()