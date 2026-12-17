from pathlib import Path
import time
import requests
import pandas as pd

BASE_DIR = Path(__file__).resolve().parent.parent
RAW_DIR = BASE_DIR / "data" / "raw"
RAW_DIR.mkdir(parents=True, exist_ok=True)

SCHEMES = {
    125497: "hdfc_top_100_direct",
    119551: "sbi_bluechip",
    120503: "icici_bluechip",
    118632: "nippon_large_cap",
    119092: "axis_bluechip",
    120841: "kotak_bluechip",
}

API_BASE = "https://api.mfapi.in/mf"


def fetch_scheme_nav(amfi_code: int, slug: str, timeout: int = 15) -> pd.DataFrame:
    """Fetch NAV JSON for a given AMFI code from mfapi.in and return a DataFrame."""
    url = f"{API_BASE}/{amfi_code}"
    resp = requests.get(url, timeout=timeout)
    resp.raise_for_status()
    payload = resp.json()

    meta = payload.get("meta", {})
    data = payload.get("data", [])

    if not data:
        print(f"[WARN] No NAV records returned for {amfi_code} ({slug})")
        return pd.DataFrame()

    df = pd.DataFrame(data)
    df["date"] = pd.to_datetime(df["date"], format="%d-%m-%Y", errors="coerce")
    df["nav"] = pd.to_numeric(df["nav"], errors="coerce")
    df["amfi_code"] = amfi_code
    df["scheme_name"] = meta.get("scheme_name", slug)
    df["fund_house"] = meta.get("fund_house", "")
    df["scheme_category"] = meta.get("scheme_category", "")
    df["scheme_type"] = meta.get("scheme_type", "")

    df = df.sort_values("date").reset_index(drop=True)

    out_path = RAW_DIR / f"live_nav_{amfi_code}_{slug}.csv"
    df.to_csv(out_path, index=False)
    print(f"[OK] Saved {len(df):,} rows -> {out_path.relative_to(BASE_DIR)}")
    return df


def main() -> None:
    combined = []
    for code, slug in SCHEMES.items():
        try:
            df = fetch_scheme_nav(code, slug)
            if not df.empty:
                combined.append(df)
            time.sleep(0.5)  # polite rate limiting
        except requests.RequestException as exc:
            print(f"[ERROR] Failed to fetch {code} ({slug}): {exc}")

    if combined:
        all_df = pd.concat(combined, ignore_index=True)
        combined_path = RAW_DIR / "live_nav_key_schemes.csv"
        all_df.to_csv(combined_path, index=False)
        print(f"\n[DONE] Combined {len(all_df):,} rows -> {combined_path.relative_to(BASE_DIR)}")


if __name__ == "__main__":
    main()