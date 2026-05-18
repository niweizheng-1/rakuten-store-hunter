import time
import random
import requests
from bs4 import BeautifulSoup
from fake_useragent import UserAgent
import config

ua = UserAgent()

SESSION = requests.Session()


def _headers():
    return {
        "User-Agent": ua.random,
        "Accept-Language": "ja,en;q=0.9",
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    }


def _get(url, params=None, retries=config.MAX_RETRIES):
    for attempt in range(retries):
        try:
            resp = SESSION.get(url, headers=_headers(), params=params, timeout=15)
            resp.raise_for_status()
            time.sleep(config.REQUEST_DELAY + random.uniform(0, 1))
            return resp
        except requests.RequestException as e:
            if attempt == retries - 1:
                print(f"  [ERROR] {url} failed after {retries} attempts: {e}")
                return None
            time.sleep(3 * (attempt + 1))
    return None


def search_stores_api(keyword="", genre_id="", page=1):
    """Use Rakuten Shop Search API if APP_ID is configured."""
    if not config.RAKUTEN_APP_ID:
        return []

    url = "https://app.rakuten.co.jp/services/api/IchibaShop/Search/20170628"
    params = {
        "applicationId": config.RAKUTEN_APP_ID,
        "keyword": keyword,
        "genreId": genre_id,
        "page": page,
        "hits": 30,
        "format": "json",
    }
    resp = _get(url, params=params)
    if not resp:
        return []

    data = resp.json()
    shops = []
    for item in data.get("shops", []):
        shops.append({
            "shop_id": item.get("shopCode", ""),
            "shop_name": item.get("shopName", ""),
            "shop_url": item.get("shopUrl", ""),
            "review_count": item.get("reviewCount", 0),
            "review_average": item.get("reviewAverage", 0),
            "genre": keyword or genre_id,
        })
    return shops


def search_stores_scrape(category_url, max_pages=5):
    """Scrape store listings from Rakuten category pages."""
    stores = []
    for page in range(1, max_pages + 1):
        url = f"{category_url}&p={page}"
        print(f"  Scraping store list page {page}: {url}")
        resp = _get(url)
        if not resp:
            break

        soup = BeautifulSoup(resp.text, "lxml")

        # Store cards in search results
        for card in soup.select("div.dui-card, li.searchresultitem"):
            name_el = card.select_one("a.title, span.store-name, a[data-ratid]")
            link_el = card.select_one("a[href*='://www.rakuten.co.jp/']")
            if not name_el or not link_el:
                continue

            shop_url = link_el["href"]
            shop_id = shop_url.rstrip("/").split("/")[-1]
            stores.append({
                "shop_id": shop_id,
                "shop_name": name_el.get_text(strip=True),
                "shop_url": shop_url,
                "review_count": None,
                "review_average": None,
                "genre": category_url,
            })

        if not stores:
            break

    return stores


def get_store_detail(shop_url: str) -> dict:
    """Scrape a store's top page for activity signals."""
    print(f"  Fetching store: {shop_url}")
    resp = _get(shop_url)
    if not resp:
        return {}

    soup = BeautifulSoup(resp.text, "lxml")

    product_count = _extract_product_count(soup)
    last_update = _extract_last_update(soup)
    review_count = _extract_review_count(soup)
    review_avg = _extract_review_avg(soup)
    has_coupon = bool(soup.select_one("a[href*='coupon'], div.coupon"))
    contact_info = _extract_contact(soup)

    return {
        "product_count": product_count,
        "last_update": last_update,
        "review_count": review_count,
        "review_average": review_avg,
        "has_coupon": has_coupon,
        "contact_info": contact_info,
        "page_title": soup.title.string.strip() if soup.title else "",
    }


def _extract_product_count(soup) -> int | None:
    for sel in ["span.item-count", "span.itemCount", "p.count em"]:
        el = soup.select_one(sel)
        if el:
            text = el.get_text(strip=True).replace(",", "")
            digits = "".join(filter(str.isdigit, text))
            if digits:
                return int(digits)
    return None


def _extract_last_update(soup) -> str | None:
    for sel in ["span.update-date", "p.updateDate", "time"]:
        el = soup.select_one(sel)
        if el:
            return el.get_text(strip=True)
    return None


def _extract_review_count(soup) -> int | None:
    el = soup.select_one("span.review-count, span.reviewCount")
    if el:
        digits = "".join(filter(str.isdigit, el.get_text()))
        return int(digits) if digits else None
    return None


def _extract_review_avg(soup) -> float | None:
    el = soup.select_one("span.review-average, span.reviewAverage")
    if el:
        try:
            return float(el.get_text(strip=True))
        except ValueError:
            pass
    return None


def _extract_contact(soup) -> str:
    """Try to find any contact info visible on the store page."""
    hints = []
    for sel in ["div.shop-info", "div.shopInfo", "p.tel", "a[href^='mailto']"]:
        el = soup.select_one(sel)
        if el:
            hints.append(el.get_text(" ", strip=True)[:200])
    return " | ".join(hints) if hints else ""
