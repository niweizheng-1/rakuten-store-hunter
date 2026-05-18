import pandas as pd
from datetime import datetime, timedelta
import config


def score_store(store: dict) -> int:
    """Return an inactivity score (0-100). Higher = more likely to be exiting."""
    score = 0
    w = config.SCORE_WEIGHTS

    product_count = store.get("product_count")
    if product_count is not None and product_count < 10:
        score += w["product_count_low"]

    review_avg = store.get("review_average")
    if review_avg is not None and 0 < review_avg < 3.5:
        score += w["store_rating_low"]

    if not store.get("has_coupon"):
        score += w["no_coupon"]

    last_update = store.get("last_update")
    if last_update:
        score += _score_last_update(last_update, w["last_update_old"])

    return min(score, 100)


def _score_last_update(text: str, weight: int) -> int:
    """Give points if last update looks old."""
    now = datetime.now()
    six_months_ago = now - timedelta(days=180)

    for fmt in ("%Y年%m月%d日", "%Y/%m/%d", "%Y-%m-%d"):
        try:
            dt = datetime.strptime(text[:10], fmt[:len(text[:10])])
            if dt < six_months_ago:
                return weight
            return 0
        except ValueError:
            continue
    return 0


def flag_inactive(stores: list[dict]) -> pd.DataFrame:
    """Score all stores and return a DataFrame sorted by inactivity."""
    for s in stores:
        s["inactivity_score"] = score_store(s)
        s["flagged"] = s["inactivity_score"] >= config.INACTIVE_THRESHOLD

    df = pd.DataFrame(stores)
    df = df.sort_values("inactivity_score", ascending=False).reset_index(drop=True)
    return df


def save_results(df: pd.DataFrame, output_dir: str = "output"):
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    csv_path = f"{output_dir}/rakuten_stores_{timestamp}.csv"
    xlsx_path = f"{output_dir}/rakuten_stores_{timestamp}.xlsx"

    df.to_csv(csv_path, index=False, encoding="utf-8-sig")
    df.to_excel(xlsx_path, index=False)

    flagged = df[df["flagged"] == True]
    flagged_path = f"{output_dir}/FLAGGED_stores_{timestamp}.csv"
    flagged.to_csv(flagged_path, index=False, encoding="utf-8-sig")

    print(f"\n Results saved:")
    print(f"  All stores  : {csv_path}  ({len(df)} stores)")
    print(f"  Excel       : {xlsx_path}")
    print(f"  Flagged     : {flagged_path}  ({len(flagged)} stores)")
    return csv_path, xlsx_path, flagged_path
