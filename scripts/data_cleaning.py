from pathlib import Path
import pandas as pd
import numpy as np

BASE_DIR = Path(__file__).resolve().parent.parent
RAW_DIR = BASE_DIR / "data" / "raw"
PROC_DIR = BASE_DIR / "data" / "processed"
PROC_DIR.mkdir(parents=True, exist_ok=True)


def find_raw(suffix: str) -> Path:
    matches = sorted(RAW_DIR.glob(f"*{suffix}"))
    if not matches:
        raise FileNotFoundError(f"Could not find raw CSV ending with '{suffix}' in {RAW_DIR}")
    return matches[0]


def clean_fund_master() -> pd.DataFrame:
    df = pd.read_csv(find_raw("01_fund_master.csv"))
    df["amfi_code"] = df["amfi_code"].astype(str).str.strip()
    df["launch_date"] = pd.to_datetime(df["launch_date"], errors="coerce").dt.strftime("%Y-%m-%d")
    df["expense_ratio_pct"] = pd.to_numeric(df["expense_ratio_pct"], errors="coerce")
    df["expense_ratio_flag"] = np.where(
        (df["expense_ratio_pct"] < 0.1) | (df["expense_ratio_pct"] > 2.5),
        "Out of Range (0.1-2.5%)",
        "OK",
    )
    df = df.drop_duplicates(subset=["amfi_code"]).reset_index(drop=True)
    df.to_csv(PROC_DIR / "clean_fund_master.csv", index=False)
    print(f"[OK] clean_fund_master.csv -> {df.shape}")
    return df


def clean_nav_history() -> pd.DataFrame:
    df = pd.read_csv(find_raw("02_nav_history.csv"))
    df["amfi_code"] = df["amfi_code"].astype(str).str.strip()
    df["date"] = pd.to_datetime(df["date"], errors="coerce")
    df["nav"] = pd.to_numeric(df["nav"], errors="coerce")
    df = df.dropna(subset=["amfi_code", "date"]).drop_duplicates(subset=["amfi_code", "date"])
    df = df[df["nav"] > 0].sort_values(["amfi_code", "date"])

    # Reindex each scheme to full business-day calendar and forward-fill holidays
    filled_parts = []
    for code, grp in df.groupby("amfi_code"):
        full_dates = pd.date_range(grp["date"].min(), grp["date"].max(), freq="B")
        g = grp.set_index("date").reindex(full_dates)
        g.index.name = "date"
        g["amfi_code"] = code
        g["nav"] = g["nav"].ffill()
        g["daily_return_pct"] = g["nav"].pct_change() * 100
        filled_parts.append(g.reset_index())

    clean = pd.concat(filled_parts, ignore_index=True)
    clean["date"] = clean["date"].dt.strftime("%Y-%m-%d")
    clean.to_csv(PROC_DIR / "clean_nav_history.csv", index=False)
    print(f"[OK] clean_nav_history.csv -> {clean.shape}")
    return clean


def clean_aum() -> pd.DataFrame:
    df = pd.read_csv(find_raw("03_aum_by_fund_house.csv"))
    df["date"] = pd.to_datetime(df["date"], errors="coerce").dt.strftime("%Y-%m-%d")
    df = df.drop_duplicates().sort_values(["date", "fund_house"]).reset_index(drop=True)
    df.to_csv(PROC_DIR / "clean_aum_by_fund_house.csv", index=False)
    print(f"[OK] clean_aum_by_fund_house.csv -> {df.shape}")
    return df


def clean_monthly_sip() -> pd.DataFrame:
    df = pd.read_csv(find_raw("04_monthly_sip_inflows.csv"))
    df = df.drop_duplicates().sort_values("month").reset_index(drop=True)
    # Recompute/fill YoY growth % if missing
    computed_yoy = df["sip_inflow_crore"].pct_change(periods=12) * 100
    df["yoy_growth_pct"] = df["yoy_growth_pct"].fillna(computed_yoy)
    df.to_csv(PROC_DIR / "clean_monthly_sip_inflows.csv", index=False)
    print(f"[OK] clean_monthly_sip_inflows.csv -> {df.shape}")
    return df


def clean_category_inflows() -> pd.DataFrame:
    df = pd.read_csv(find_raw("05_category_inflows.csv"))
    df = df.drop_duplicates().sort_values(["month", "category"]).reset_index(drop=True)
    df.to_csv(PROC_DIR / "clean_category_inflows.csv", index=False)
    print(f"[OK] clean_category_inflows.csv -> {df.shape}")
    return df


def clean_folio_count() -> pd.DataFrame:
    df = pd.read_csv(find_raw("06_industry_folio_count.csv"))
    df = df.drop_duplicates().sort_values("month").reset_index(drop=True)
    df.to_csv(PROC_DIR / "clean_industry_folio_count.csv", index=False)
    print(f"[OK] clean_industry_folio_count.csv -> {df.shape}")
    return df


def clean_scheme_performance() -> pd.DataFrame:
    df = pd.read_csv(find_raw("07_scheme_performance.csv"))
    df["amfi_code"] = df["amfi_code"].astype(str).str.strip()
    num_cols = [
        "return_1yr_pct", "return_3yr_pct", "return_5yr_pct", "benchmark_3yr_pct",
        "alpha", "beta", "sharpe_ratio", "sortino_ratio",
        "std_dev_ann_pct", "max_drawdown_pct", "expense_ratio_pct",
    ]
    for col in num_cols:
        df[col] = pd.to_numeric(df[col], errors="coerce")

    df["negative_sharpe_flag"] = df["sharpe_ratio"] < 0
    df["expense_ratio_flag"] = np.where(
        (df["expense_ratio_pct"] < 0.1) | (df["expense_ratio_pct"] > 2.5),
        "Out of Range (0.1-2.5%)",
        "OK",
    )
    df = df.drop_duplicates(subset=["amfi_code"]).reset_index(drop=True)
    df.to_csv(PROC_DIR / "clean_scheme_performance.csv", index=False)
    print(f"[OK] clean_scheme_performance.csv -> {df.shape}")
    return df


def clean_investor_transactions() -> pd.DataFrame:
    df = pd.read_csv(find_raw("08_investor_transactions.csv"))
    df["amfi_code"] = df["amfi_code"].astype(str).str.strip()
    df["transaction_date"] = pd.to_datetime(df["transaction_date"], errors="coerce").dt.strftime("%Y-%m-%d")

    tx_map = {"sip": "SIP", "lumpsum": "Lumpsum", "redemption": "Redemption"}
    df["transaction_type"] = (
        df["transaction_type"].astype(str).str.strip().str.lower().map(tx_map).fillna(df["transaction_type"])
    )
    df["amount_inr"] = pd.to_numeric(df["amount_inr"], errors="coerce")
    df = df[df["amount_inr"] > 0].drop_duplicates().reset_index(drop=True)
    df.insert(0, "tx_id", range(1, len(df) + 1))

    df.to_csv(PROC_DIR / "clean_investor_transactions.csv", index=False)
    print(f"[OK] clean_investor_transactions.csv -> {df.shape}")
    print(f"     transaction_type values: {df['transaction_type'].value_counts().to_dict()}")
    print(f"     kyc_status values      : {df['kyc_status'].value_counts().to_dict()}")
    return df


def clean_portfolio_holdings() -> pd.DataFrame:
    df = pd.read_csv(find_raw("09_portfolio_holdings.csv"))
    df["amfi_code"] = df["amfi_code"].astype(str).str.strip()
    df["portfolio_date"] = pd.to_datetime(df["portfolio_date"], errors="coerce").dt.strftime("%Y-%m-%d")
    df = df.drop_duplicates().reset_index(drop=True)
    df.to_csv(PROC_DIR / "clean_portfolio_holdings.csv", index=False)
    print(f"[OK] clean_portfolio_holdings.csv -> {df.shape}")
    return df


def clean_benchmark_indices() -> pd.DataFrame:
    df = pd.read_csv(find_raw("10_benchmark_indices.csv"))
    df["date"] = pd.to_datetime(df["date"], errors="coerce").dt.strftime("%Y-%m-%d")
    df = df.drop_duplicates(subset=["date", "index_name"]).sort_values(["index_name", "date"]).reset_index(drop=True)
    df.to_csv(PROC_DIR / "clean_benchmark_indices.csv", index=False)
    print(f"[OK] clean_benchmark_indices.csv -> {df.shape}")
    return df


def main() -> None:
    clean_fund_master()
    clean_nav_history()
    clean_aum()
    clean_monthly_sip()
    clean_category_inflows()
    clean_folio_count()
    clean_scheme_performance()
    clean_investor_transactions()
    clean_portfolio_holdings()
    clean_benchmark_indices()
    print("\n[DONE] All 10 cleaned CSVs saved to data/processed/")


if __name__ == "__main__":
    main()