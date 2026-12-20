from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from scipy import stats

BASE_DIR = Path(__file__).resolve().parent.parent
PROC_DIR = BASE_DIR / "data" / "processed"
OUT_DIR = BASE_DIR / "reports" / "performance"
OUT_DIR.mkdir(parents=True, exist_ok=True)

TRADING_DAYS = 252
RF_ANNUAL = 0.065
RF_DAILY = RF_ANNUAL / TRADING_DAYS


def compute_cagr(series: pd.Series, years: int) -> float:
    needed = years * TRADING_DAYS
    if len(series) < needed:
        return np.nan
    start_val = series.iloc[-needed]
    end_val = series.iloc[-1]
    if start_val <= 0 or end_val <= 0:
        return np.nan
    return ((end_val / start_val) ** (1.0 / years) - 1.0) * 100.0


def main() -> None:
    fund = pd.read_csv(PROC_DIR / "clean_fund_master.csv")
    nav = pd.read_csv(PROC_DIR / "clean_nav_history.csv", parse_dates=["date"])
    bench = pd.read_csv(PROC_DIR / "clean_benchmark_indices.csv", parse_dates=["date"])

    fund["amfi_code"] = fund["amfi_code"].astype(str).str.strip()
    nav["amfi_code"] = nav["amfi_code"].astype(str).str.strip()
    nav = nav.sort_values(["amfi_code", "date"]).reset_index(drop=True)

    nav["daily_return"] = nav.groupby("amfi_code")["nav"].pct_change()
    nav[["amfi_code", "date", "nav", "daily_return"]].to_csv(
        OUT_DIR / "returns_computed.csv", index=False
    )

    bench = bench.sort_values(["index_name", "date"]).reset_index(drop=True)
    bench["index_name_norm"] = bench["index_name"].astype(str).str.upper().str.replace(" ", "", regex=False)
    bench["daily_return"] = bench.groupby("index_name_norm")["close_value"].pct_change()

    bench_pivot = bench.pivot(index="date", columns="index_name_norm", values="daily_return")
    bench_close_pivot = bench.pivot(index="date", columns="index_name_norm", values="close_value")

    primary_bench_col = "NIFTY100" if "NIFTY100" in bench_pivot.columns else bench_pivot.columns[0]
    secondary_bench_col = "NIFTY50" if "NIFTY50" in bench_pivot.columns else None

    cagr_rows = []
    sharpe_rows = []
    sortino_rows = []
    ab_rows = []
    mdd_rows = []

    for code, grp in nav.groupby("amfi_code"):
        g = grp.dropna(subset=["daily_return"]).copy()
        r = g["daily_return"]
        n = len(r)
        if n < 2:
            continue

        ann_return = ((1.0 + r).prod() ** (TRADING_DAYS / n) - 1.0) * 100.0
        cagr_1y = compute_cagr(grp["nav"], 1)
        cagr_3y = compute_cagr(grp["nav"], 3)
        cagr_5y = compute_cagr(grp["nav"], 5)
        cagr_rows.append({
            "amfi_code": code,
            "trading_days": n,
            "annualised_return_pct": round(ann_return, 4),
            "cagr_1yr_pct": round(cagr_1y, 4) if pd.notna(cagr_1y) else np.nan,
            "cagr_3yr_pct": round(cagr_3y, 4) if pd.notna(cagr_3y) else np.nan,
            "cagr_5yr_pct": round(cagr_5y, 4) if pd.notna(cagr_5y) else np.nan,
        })

        excess = r - RF_DAILY
        std_r = r.std()
        sharpe = (excess.mean() / std_r) * np.sqrt(TRADING_DAYS) if std_r > 0 else np.nan
        sharpe_rows.append({
            "amfi_code": code,
            "mean_daily_return": round(r.mean(), 6),
            "std_dev_ann_pct": round(std_r * np.sqrt(TRADING_DAYS) * 100.0, 4),
            "sharpe_ratio": round(sharpe, 4) if pd.notna(sharpe) else np.nan,
        })

        neg_r = r[r < 0]
        downside_std = neg_r.std() if len(neg_r) > 1 else np.nan
        sortino = (excess.mean() / downside_std) * np.sqrt(TRADING_DAYS) if pd.notna(downside_std) and downside_std > 0 else np.nan
        sortino_rows.append({
            "amfi_code": code,
            "downside_std_ann_pct": round(downside_std * np.sqrt(TRADING_DAYS) * 100.0, 4) if pd.notna(downside_std) else np.nan,
            "sortino_ratio": round(sortino, 4) if pd.notna(sortino) else np.nan,
        })

        merged = pd.merge(
            g[["date", "daily_return"]],
            bench_pivot[[primary_bench_col]].rename(columns={primary_bench_col: "bench_ret"}),
            on="date",
            how="inner",
        ).dropna()

        if len(merged) > 10:
            slope, intercept, r_val, _, _ = stats.linregress(merged["bench_ret"], merged["daily_return"])
            alpha_ann = intercept * TRADING_DAYS * 100.0
            tracking_err = (merged["daily_return"] - merged["bench_ret"]).std() * np.sqrt(TRADING_DAYS) * 100.0
        else:
            slope, alpha_ann, tracking_err, r_val = np.nan, np.nan, np.nan, np.nan

        ab_rows.append({
            "amfi_code": code,
            "benchmark_used": primary_bench_col,
            "alpha_ann_pct": round(alpha_ann, 4) if pd.notna(alpha_ann) else np.nan,
            "beta": round(slope, 4) if pd.notna(slope) else np.nan,
            "r_squared": round(r_val ** 2, 4) if pd.notna(r_val) else np.nan,
            "tracking_error_pct": round(tracking_err, 4) if pd.notna(tracking_err) else np.nan,
        })

        running_max = grp["nav"].cummax()
        drawdown = (grp["nav"] / running_max) - 1.0
        min_idx = drawdown.idxmin()
        mdd_rows.append({
            "amfi_code": code,
            "max_drawdown_pct": round(drawdown.loc[min_idx] * 100.0, 4),
            "worst_drawdown_date": grp.loc[min_idx, "date"].strftime("%Y-%m-%d"),
        })

    cagr_df = pd.DataFrame(cagr_rows)
    sharpe_df = pd.DataFrame(sharpe_rows)
    sortino_df = pd.DataFrame(sortino_rows)
    ab_df = pd.DataFrame(ab_rows)
    mdd_df = pd.DataFrame(mdd_rows)

    cagr_df.to_csv(OUT_DIR / "cagr_report.csv", index=False)
    sharpe_df.to_csv(OUT_DIR / "sharpe_values.csv", index=False)
    sortino_df.to_csv(OUT_DIR / "sortino_values.csv", index=False)
    ab_df.to_csv(OUT_DIR / "alpha_beta.csv", index=False)
    mdd_df.to_csv(OUT_DIR / "max_drawdown.csv", index=False)

    scorecard = (
        fund[["amfi_code", "scheme_name", "fund_house", "category", "sub_category", "expense_ratio_pct"]]
        .merge(cagr_df, on="amfi_code", how="left")
        .merge(sharpe_df[["amfi_code", "std_dev_ann_pct", "sharpe_ratio"]], on="amfi_code", how="left")
        .merge(sortino_df[["amfi_code", "sortino_ratio"]], on="amfi_code", how="left")
        .merge(ab_df[["amfi_code", "alpha_ann_pct", "beta", "tracking_error_pct"]], on="amfi_code", how="left")
        .merge(mdd_df[["amfi_code", "max_drawdown_pct", "worst_drawdown_date"]], on="amfi_code", how="left")
    )

    ret_col = "cagr_3yr_pct" if scorecard["cagr_3yr_pct"].notna().sum() >= 10 else "annualised_return_pct"
    scorecard["r_ret"] = scorecard[ret_col].rank(pct=True)
    scorecard["r_sharpe"] = scorecard["sharpe_ratio"].rank(pct=True)
    scorecard["r_alpha"] = scorecard["alpha_ann_pct"].rank(pct=True)
    scorecard["r_exp_inv"] = scorecard["expense_ratio_pct"].rank(pct=True, ascending=False)
    scorecard["r_mdd_inv"] = scorecard["max_drawdown_pct"].rank(pct=True, ascending=True)

    scorecard["composite_score"] = (
        0.30 * scorecard["r_ret"]
        + 0.25 * scorecard["r_sharpe"]
        + 0.20 * scorecard["r_alpha"]
        + 0.15 * scorecard["r_exp_inv"]
        + 0.10 * scorecard["r_mdd_inv"]
    ) * 100.0
    scorecard["composite_score"] = scorecard["composite_score"].round(2)

    scorecard = scorecard.drop(columns=["r_ret", "r_sharpe", "r_alpha", "r_exp_inv", "r_mdd_inv"])
    scorecard = scorecard.sort_values("composite_score", ascending=False).reset_index(drop=True)
    scorecard.insert(0, "rank", range(1, len(scorecard) + 1))
    scorecard.to_csv(OUT_DIR / "fund_scorecard.csv", index=False)

    top5 = scorecard.head(5)
    top5_codes = top5["amfi_code"].tolist()
    nav_pivot = nav[nav["amfi_code"].isin(top5_codes)].pivot(index="date", columns="amfi_code", values="nav")
    nav_3y = nav_pivot.iloc[-3 * TRADING_DAYS:] if len(nav_pivot) > 3 * TRADING_DAYS else nav_pivot
    nav_norm = (nav_3y / nav_3y.iloc[0]) * 100.0

    plt.figure(figsize=(13, 6))
    for code in top5_codes:
        label = fund.loc[fund["amfi_code"] == code, "scheme_name"].iloc[0][:28]
        plt.plot(nav_norm.index, nav_norm[code], linewidth=1.6, label=label)

    for bcol in [c for c in [secondary_bench_col, primary_bench_col] if c and c in bench_close_pivot.columns]:
        b_series = bench_close_pivot[bcol].reindex(nav_3y.index).ffill()
        b_norm = (b_series / b_series.iloc[0]) * 100.0
        plt.plot(b_norm.index, b_norm, linewidth=2.2, linestyle="--", label=f"Benchmark: {bcol}")

    plt.title("Top 5 Funds vs Benchmark Indices (Normalized Base = 100, 3Y)")
    plt.xlabel("Date")
    plt.ylabel("Indexed Value (Base 100)")
    plt.legend(loc="upper left", fontsize=8.5)
    plt.tight_layout()
    plt.savefig(OUT_DIR / "benchmark_chart.png", dpi=120)
    plt.close()

    print("[DONE] Day 4 outputs saved to reports/performance/")
    print("\nTop 5 Funds by Composite Score:")
    print(scorecard[["rank", "scheme_name", "category", "sharpe_ratio", "alpha_ann_pct", "max_drawdown_pct", "composite_score"]].head(5).to_string(index=False))


if __name__ == "__main__":
    main()