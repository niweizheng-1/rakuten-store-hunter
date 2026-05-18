"""
Rakuten Store Hunter
====================
Collects Rakuten Ichiba store data and flags stores that show signs of
low activity (possibly looking to exit the platform).

Usage:
    python main.py                     # scrape default categories
    python main.py --max 200           # limit to 200 stores
    python main.py --api               # use Rakuten API (requires APP_ID in .env)
"""

import argparse
import os
import sys

import config
from scraper.rakuten_scraper import search_stores_api, search_stores_scrape, get_store_detail
from scraper.analyzer import flag_inactive, save_results

# Default Rakuten category pages to search
DEFAULT_CATEGORIES = [
    "https://search.rakuten.co.jp/search/mall/?s=4&p=1",   # sort by review count asc (less active)
    "https://search.rakuten.co.jp/search/mall/?s=6&p=1",   # sort by new arrivals desc
]

# Category IDs for API mode
DEFAULT_KEYWORDS = ["雑貨", "アパレル", "食品", "家電"]


def collect_stores(use_api: bool, max_stores: int) -> list[dict]:
    stores = []
    seen = set()

    if use_api and config.RAKUTEN_APP_ID:
        print("[API MODE] Using Rakuten Shop Search API")
        for kw in DEFAULT_KEYWORDS:
            for page in range(1, 4):
                batch = search_stores_api(keyword=kw, page=page)
                for s in batch:
                    if s["shop_id"] not in seen:
                        seen.add(s["shop_id"])
                        stores.append(s)
                if len(stores) >= max_stores:
                    break
            if len(stores) >= max_stores:
                break
    else:
        print("[SCRAPE MODE] Scraping store listing pages")
        for cat_url in DEFAULT_CATEGORIES:
            batch = search_stores_scrape(cat_url, max_pages=3)
            for s in batch:
                if s["shop_id"] not in seen:
                    seen.add(s["shop_id"])
                    stores.append(s)
            if len(stores) >= max_stores:
                break

    return stores[:max_stores]


def enrich_stores(stores: list[dict]) -> list[dict]:
    print(f"\n[ENRICH] Fetching detail pages for {len(stores)} stores...")
    enriched = []
    for i, store in enumerate(stores, 1):
        print(f"  [{i}/{len(stores)}] {store['shop_name']}")
        detail = get_store_detail(store["shop_url"])
        enriched.append({**store, **detail})
    return enriched


def main():
    parser = argparse.ArgumentParser(description="Rakuten Store Hunter")
    parser.add_argument("--max", type=int, default=config.MAX_STORES,
                        help=f"Max stores to collect (default: {config.MAX_STORES})")
    parser.add_argument("--api", action="store_true",
                        help="Use Rakuten API (requires RAKUTEN_APP_ID in .env)")
    parser.add_argument("--no-enrich", action="store_true",
                        help="Skip detail page fetching (faster, less data)")
    args = parser.parse_args()

    os.makedirs(config.OUTPUT_DIR, exist_ok=True)

    print("=" * 50)
    print("  Rakuten Store Hunter")
    print(f"  Max stores : {args.max}")
    print(f"  Mode       : {'API' if args.api else 'Scrape'}")
    print("=" * 50)

    stores = collect_stores(use_api=args.api, max_stores=args.max)
    print(f"\nCollected {len(stores)} unique stores.")

    if not args.no_enrich:
        stores = enrich_stores(stores)

    df = flag_inactive(stores)

    flagged = df[df["flagged"] == True]
    print(f"\n{'='*50}")
    print(f"  Flagged as possibly exiting: {len(flagged)} / {len(df)}")
    if not flagged.empty:
        print(flagged[["shop_name", "shop_url", "inactivity_score", "contact_info"]].head(10).to_string())
    print("=" * 50)

    save_results(df, config.OUTPUT_DIR)


if __name__ == "__main__":
    main()
