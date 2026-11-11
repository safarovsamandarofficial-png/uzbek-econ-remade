import logging

import cbu_scraper
# import cpi_scraper
# import golden_pages_utility_tariffs_scraper
# import fuel_scraper
import gold_scraper
# import job_scraper
# import uzex_scraper
# import olx
from database import engine

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s",
)
logger = logging.getLogger(__name__)

SCRAPERS = [
    # ("Exchange Rates", cbu_scraper, "raw_exchange"),
    # ("Fuel Prices", fuel_scraper, "raw_fuel"),
    ("Gold Prices", gold_scraper, "raw_gold"),
    # ("Energy Tariffs", golden_pages_utility_tariffs_scraper, "utility_tariffs"),
    # ("Job Postings", job_scraper, "raw_jobs"),
    # ("UZEX Commodities", uzex_scraper, "raw_uzex"),
    # ("Inflation CPI", cpi_scraper, "raw_cpi"),
    # ("OLX", olx, "raw_olx_listings")
]


def save_to_database(df, table_name, schema="raw"):
    if df is None or df.empty:
        logger.warning("No data to save for %s.", table_name)
        return True

    df.columns = [column.lower() for column in df.columns]

    success_count = 0
    skip_count = 0
    
    for i in range(len(df)):
        single_row = df.iloc[[i]]
        try:
            with engine.begin() as conn:
                single_row.to_sql(
                    table_name,
                    con=conn,
                    schema=schema,
                    if_exists="append",
                    index=False,
                )
                success_count += 1
        except Exception as e:
            if "unique" in str(e).lower() or "duplicate key" in str(e).lower():
                skip_count += 1
            else:
                logger.error("Error on row %s for %s: %s", i, table_name, e)

    logger.info("%s — added: %s | skipped: %s", table_name, success_count, skip_count)
    return True

'''
def filter_unchanged_utilities(df):
    """Removes rows from df if the value matches the last entry in the DB."""
    if df is None or df.empty:
        return df
        
    engine = get_engine()
    rows_to_keep = []

    for _, row in df.iterrows():
        print(f"DEBUG: Scraper says {row['rate_type']} is {row['value']}")
        query = text("""
            SELECT value FROM market_data 
            WHERE rate_type = :label 
            ORDER BY date DESC LIMIT 1
        """)
        
        with engine.connect() as conn:
            last_entry = conn.execute(query, {"label": row['rate_type']}).fetchone()
        
        # Logic: If no previous data exists OR the price has changed, we keep it
        if last_entry is None or float(last_entry[0]) != float(row['value']):
            rows_to_keep.append(row)
        else:
            print(f"ℹ️ {row['rate_type']} value ({row['value']}) is unchanged. Skipping.")

    return pd.DataFrame(rows_to_keep)
'''

def run_pipeline():
    logger.info("Starting Uzbekistan data pipeline...")

    for name, module, raw_table in SCRAPERS:
        try:
            logger.info("Fetching %s...", name)
            df = module.fetch()

            if df is not None and not df.empty:
                logger.info("Fetched %s rows from %s", len(df), name)
                save_to_database(df, table_name=raw_table, schema="raw")
            else:
                logger.warning("%s returned no data.", name)

        except Exception as e:
            logger.error("Critical error in %s: %s", name, e)

    logger.info("Scrapers done. Run dbt now.")


if __name__ == "__main__":
    run_pipeline()
