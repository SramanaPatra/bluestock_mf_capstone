from pathlib import Path
import pandas as pd
from sqlalchemy import create_engine, text

BASE_DIR = Path(__file__).resolve().parent.parent
PROC_DIR = BASE_DIR / "data" / "processed"
DB_PATH = BASE_DIR / "data" / "db" / "bluestock_mf.db"
SCHEMA_PATH = BASE_DIR / "sql" / "schema.sql"


def main() -> None:
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    if DB_PATH.exists():
        DB_PATH.unlink()  # clean rebuild

    engine = create_engine(f"sqlite:///{DB_PATH}")

    # Apply DDL schema
    schema_sql = SCHEMA_PATH.read_text(encoding="utf-8")
    with engine.begin() as conn:
        for stmt in schema_sql.split(";"):
            stmt = stmt.strip()
            if stmt:
                conn.execute(text(stmt))

    # Load cleaned DataFrames
    dim_fund = pd.read_csv(PROC_DIR / "clean_fund_master.csv")
    fact_nav = pd.read_csv(PROC_DIR / "clean_nav_history.csv")
    fact_tx = pd.read_csv(PROC_DIR / "clean_investor_transactions.csv")
    fact_perf = pd.read_csv(PROC_DIR / "clean_scheme_performance.csv")
    fact_port = pd.read_csv(PROC_DIR / "clean_portfolio_holdings.csv")
    fact_aum = pd.read_csv(PROC_DIR / "clean_aum_by_fund_house.csv")
    fact_sip = pd.read_csv(PROC_DIR / "clean_monthly_sip_inflows.csv")

    # Build dim_date from fact_nav dates
    dates = pd.to_datetime(fact_nav["date"].dropna().unique()).sort_values()
    dim_date = pd.DataFrame({
        "date_id": dates.strftime("%Y%m%d"),
        "date": dates.strftime("%Y-%m-%d"),
        "year": dates.year,
        "month": dates.month,
        "quarter": dates.quarter,
        "is_weekday": (dates.dayofweek < 5).astype(int),
    })

    tables = {
        "dim_fund": dim_fund,
        "dim_date": dim_date,
        "fact_nav": fact_nav,
        "fact_transactions": fact_tx,
        "fact_performance": fact_perf,
        "fact_portfolio": fact_port,
        "fact_aum": fact_aum,
        "fact_sip_industry": fact_sip,
    }

    for name, df in tables.items():
        df.to_sql(name, engine, if_exists="append", index=False)

    # Verify row counts
    print(f"Database loaded: {DB_PATH}")
    with engine.connect() as conn:
        for name, df in tables.items():
            db_count = conn.execute(text(f"SELECT COUNT(*) FROM {name}")).scalar()
            status = "MATCH" if db_count == len(df) else "MISMATCH"
            print(f"  {name:<20} csv={len(df):>7,} | db={db_count:>7,} [{status}]")


if __name__ == "__main__":
    main()