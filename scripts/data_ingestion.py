from pathlib import Path
import pandas as pd

BASE_DIR = Path(__file__).resolve().parent.parent
RAW_DIR = BASE_DIR / "data" / "raw"


def inspect_csvs(csv_paths: list[Path]) -> dict[str, pd.DataFrame]:
    """Load each CSV, print shape/dtypes/head, and report basic anomalies."""
    datasets: dict[str, pd.DataFrame] = {}

    for path in csv_paths:
        print("=" * 80)
        print(f"FILE: {path.name}")
        try:
            df = pd.read_csv(path, low_memory=False)
        except Exception as exc:
            print(f"[ERROR] Could not read {path.name}: {exc}")
            continue

        datasets[path.stem] = df
        print(f"Shape : {df.shape}")
        print("\nDtypes:")
        print(df.dtypes)
        print("\nHead:")
        print(df.head(3))

        # Basic anomaly checks
        null_counts = df.isna().sum()
        null_cols = null_counts[null_counts > 0]
        dup_count = df.duplicated().sum()
        print("\nAnomalies:")
        if not null_cols.empty:
            print(f"  - Null columns:\n{null_cols.to_string()}")
        else:
            print("  - Null columns: None")
        print(f"  - Duplicate rows: {dup_count}")

    return datasets


def find_dataset(datasets: dict[str, pd.DataFrame], keyword: str) -> pd.DataFrame | None:
    """Case-insensitive lookup for a dataset matching a keyword."""
    for name, df in datasets.items():
        if keyword in name.lower():
            return df
    return None


def pick_col(df: pd.DataFrame, candidates: list[str]) -> str | None:
    """Return the first matching column name (case-insensitive)."""
    lower_map = {c.lower(): c for c in df.columns}
    for cand in candidates:
        if cand.lower() in lower_map:
            return lower_map[cand.lower()]
    return None


def explore_fund_master(fund_master: pd.DataFrame) -> None:
    print("\n" + "=" * 80)
    print("FUND MASTER EXPLORATION")
    cols_to_explore = {
        "Fund Houses": ["fund_house", "amc", "amc_name"],
        "Categories": ["category", "scheme_category"],
        "Sub-Categories": ["sub_category", "subcategory", "scheme_sub_category"],
        "Risk Grades": ["risk_grade", "risk", "riskometer", "risk_level"],
    }
    for label, candidates in cols_to_explore.items():
        col = pick_col(fund_master, candidates)
        if col:
            uniques = fund_master[col].dropna().unique()
            print(f"\n{label} ({col}) — {len(uniques)} unique:")
            print(sorted(map(str, uniques))[:30])
        else:
            print(f"\n{label}: column not found (available: {list(fund_master.columns)})")


def validate_amfi_codes(fund_master: pd.DataFrame, nav_history: pd.DataFrame) -> None:
    print("\n" + "=" * 80)
    print("AMFI CODE VALIDATION SUMMARY")
    fm_col = pick_col(fund_master, ["amfi_code", "scheme_code", "amfi"])
    nh_col = pick_col(nav_history, ["amfi_code", "scheme_code", "amfi"])

    if not fm_col or not nh_col:
        print(f"[WARN] Could not locate AMFI code column (fund_master={fm_col}, nav_history={nh_col})")
        return

    fm_codes = set(fund_master[fm_col].dropna().astype(str).str.strip())
    nh_codes = set(nav_history[nh_col].dropna().astype(str).str.strip())

    missing_in_nav = sorted(fm_codes - nh_codes)
    extra_in_nav = sorted(nh_codes - fm_codes)

    print(f"Total unique AMFI codes in fund_master : {len(fm_codes)}")
    print(f"Total unique AMFI codes in nav_history : {len(nh_codes)}")
    print(f"In fund_master but MISSING in nav_history: {len(missing_in_nav)}")
    if missing_in_nav:
        print(f"  Sample missing codes: {missing_in_nav[:15]}")
    print(f"In nav_history but NOT in fund_master   : {len(extra_in_nav)}")
    if extra_in_nav:
        print(f"  Sample extra codes  : {extra_in_nav[:15]}")


def main() -> None:
    # Exclude generated live_nav_* files when inspecting the 10 provided CSVs
    csv_paths = sorted(
        p for p in RAW_DIR.glob("*.csv") if not p.name.startswith("live_nav_")
    )
    if not csv_paths:
        print(f"[WARN] No raw CSVs found in {RAW_DIR}. Place your 10 CSV files there and re-run.")
        return

    print(f"Found {len(csv_paths)} raw CSV files in {RAW_DIR}\n")
    datasets = inspect_csvs(csv_paths)

    fund_master = find_dataset(datasets, "fund_master")
    nav_history = find_dataset(datasets, "nav_history")

    if fund_master is not None:
        explore_fund_master(fund_master)
    else:
        print("\n[WARN] fund_master CSV not found.")

    if fund_master is not None and nav_history is not None:
        validate_amfi_codes(fund_master, nav_history)
    else:
        print("\n[WARN] Skipping AMFI validation (requires both fund_master and nav_history).")


if __name__ == "__main__":
    main()