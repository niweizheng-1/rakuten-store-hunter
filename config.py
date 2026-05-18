import os
from dotenv import load_dotenv

load_dotenv()

# Rakuten API (optional - improves data quality)
# Get free key at: https://webservice.rakuten.co.jp/
RAKUTEN_APP_ID = os.getenv("RAKUTEN_APP_ID", "")

# Scraping settings
REQUEST_DELAY = 2.0        # seconds between requests (be polite)
MAX_STORES = 500           # max stores to collect per run
MAX_RETRIES = 3

# Inactivity scoring weights
SCORE_WEIGHTS = {
    "no_reviews_90d": 30,    # no reviews in 90 days
    "product_count_low": 20, # fewer than 10 products
    "last_update_old": 25,   # last update > 6 months ago
    "store_rating_low": 15,  # rating below 3.5
    "no_coupon": 10,         # no active coupons (cleared out)
}

# Threshold: stores scoring above this are flagged as "possibly exiting"
INACTIVE_THRESHOLD = 40

OUTPUT_DIR = "output"
