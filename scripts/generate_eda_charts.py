from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns

BASE_DIR = Path(__file__).resolve().parent.parent
PROC_DIR = BASE_DIR / "data" / "processed"
CHART_DIR = BASE_DIR / "reports" / "charts"
CHART_DIR.mkdir(parents=True, exist_ok=True)

sns.set_theme(style="whitegrid", palette="deep")
plt.rcParams["figure.dpi"] = 120
plt.rcParams["savefig.bbox"] = "tight"


def save_fig(name: str) -> None:
    plt.savefig(CHART_DIR / name)
    plt.close()
    print(f"[OK] Saved {name}")


def main() -> None:
    fund = pd.read_csv(PROC_DIR / "clean_fund_master.csv")
    nav = pd.read_csv(PROC_DIR / "clean_nav_history.csv", parse_dates=["date"])
    aum = pd.read_csv(PROC_DIR / "clean_aum_by_fund_house.csv", parse_dates=["date"])
    sip = pd.read_csv(PROC_DIR / "clean_monthly_sip_inflows.csv")
    cat_inflow = pd.read_csv(PROC_DIR / "clean_category_inflows.csv")
    folio = pd.read_csv(PROC_DIR / "clean_industry_folio_count.csv")
    perf = pd.read_csv(PROC_DIR / "clean_scheme_performance.csv")
    tx = pd.read_csv(PROC_DIR / "clean_investor_transactions.csv", parse_dates=["transaction_date"])
    port = pd.read_csv(PROC_DIR / "clean_portfolio_holdings.csv")

    fund["amfi_code"] = fund["amfi_code"].astype(str)
    nav["amfi_code"] = nav["amfi_code"].astype(str)
    perf["amfi_code"] = perf["amfi_code"].astype(str)
    tx["amfi_code"] = tx["amfi_code"].astype(str)

    # 1. NAV Trend Lines (All 40 schemes normalized to base 100)
    nav_sorted = nav.sort_values(["amfi_code", "date"]).copy()
    nav_sorted["norm_nav"] = nav_sorted.groupby("amfi_code")["nav"].transform(lambda s: (s / s.iloc[0]) * 100)
    plt.figure(figsize=(13, 6))
    for _, grp in nav_sorted.groupby("amfi_code"):
        plt.plot(grp["date"], grp["norm_nav"], alpha=0.45, linewidth=1.0)
    plt.title("Normalized NAV Trends Across All 40 Schemes (Base = 100, 2022–2026)")
    plt.xlabel("Date")
    plt.ylabel("Indexed NAV (Base 100)")
    save_fig("01_nav_trends_all_schemes.png")

    # 2. AUM Growth by Fund House (Grouped Bar, latest year per quarter/year)
    aum["year"] = aum["date"].dt.year
    aum_yearly = aum.groupby(["year", "fund_house"], as_index=False)["aum_lakh_crore"].mean()
    plt.figure(figsize=(13, 6))
    sns.barplot(data=aum_yearly, x="fund_house", y="aum_lakh_crore", hue="year")
    plt.title("Average AUM Growth by Fund House (2022–2025)")
    plt.xlabel("Fund House")
    plt.ylabel("AUM (Rs. Lakh Crore)")
    plt.xticks(rotation=35, ha="right")
    plt.legend(title="Year")
    save_fig("02_aum_growth_by_amc.png")

    # 3. Monthly SIP Inflow Time Series with Dec 2025 Milestone
    sip_sorted = sip.sort_values("month").copy()
    plt.figure(figsize=(13, 5))
    plt.plot(sip_sorted["month"], sip_sorted["sip_inflow_crore"], marker="o", linewidth=2, color="#1f77b4")
    if "2025-12" in sip_sorted["month"].values:
        val = sip_sorted.loc[sip_sorted["month"] == "2025-12", "sip_inflow_crore"].iloc[0]
        plt.annotate(
            f"Dec 2025: Rs. {val:,} Cr",
            xy=("2025-12", val),
            xytext=("2025-01", val * 0.92),
            arrowprops={"arrowstyle": "->", "color": "crimson"},
            fontsize=10,
            color="crimson",
            fontweight="bold",
        )
    plt.title("Monthly SIP Inflow Trend (Jan 2022 – Dec 2025)")
    plt.xlabel("Month")
    plt.ylabel("SIP Inflow (Rs. Crore)")
    plt.xticks(range(0, len(sip_sorted), 4), sip_sorted["month"].iloc[::4], rotation=45)
    save_fig("03_monthly_sip_inflow_trend.png")

    # 4. Category-wise Net Inflow Heatmap
    cat_pivot = cat_inflow.pivot(index="category", columns="month", values="net_inflow_crore")
    plt.figure(figsize=(13, 6))
    sns.heatmap(cat_pivot, cmap="RdYlGn", center=0, annot=False, linewidths=0.3)
    plt.title("Category-Wise Net Inflows Heatmap (Rs. Crore)")
    plt.xlabel("Month")
    plt.ylabel("Category")
    save_fig("04_category_inflow_heatmap.png")

    # 5. Investor Age Group Distribution (Pie)
    age_counts = tx["age_group"].value_counts()
    plt.figure(figsize=(7, 7))
    plt.pie(age_counts.values, labels=age_counts.index, autopct="%1.1f%%", startangle=140)
    plt.title("Transaction Share by Investor Age Group")
    save_fig("05_investor_age_distribution.png")

    # 6. SIP Amount Box Plot by Age Group
    sip_tx = tx[tx["transaction_type"] == "SIP"]
    plt.figure(figsize=(10, 5))
    sns.boxplot(data=sip_tx, x="age_group", y="amount_inr", order=sorted(sip_tx["age_group"].unique()))
    plt.title("SIP Amount Distribution by Age Group")
    plt.xlabel("Age Group")
    plt.ylabel("SIP Amount (INR)")
    plt.ylim(0, sip_tx["amount_inr"].quantile(0.95) * 1.15)
    save_fig("06_sip_amount_by_age_boxplot.png")

    # 7. Geographic Distribution: SIP Amount by State (Horizontal Bar)
    state_sip = sip_tx.groupby("state")["amount_inr"].sum().sort_values(ascending=True) / 1e7
    plt.figure(figsize=(10, 6))
    state_sip.plot(kind="barh", color="#2ca02c")
    plt.title("Total SIP Amount by State (Rs. Crore)")
    plt.xlabel("Total SIP Amount (Rs. Crore)")
    plt.ylabel("State")
    save_fig("07_sip_amount_by_state.png")

    # 8. T30 vs B30 City Tier Share (Pie)
    tier_amt = tx.groupby("city_tier")["amount_inr"].sum()
    plt.figure(figsize=(6.5, 6.5))
    plt.pie(tier_amt.values, labels=tier_amt.index, autopct="%1.1f%%", startangle=90, colors=["#4c72b0", "#dd8452"])
    plt.title("Transaction Volume Share: T30 vs B30 Cities")
    save_fig("08_t30_vs_b30_share.png")

    # 9. Industry Folio Count Growth
    folio_sorted = folio.sort_values("month")
    plt.figure(figsize=(11, 5))
    plt.plot(folio_sorted["month"], folio_sorted["total_folios_crore"], marker="o", linewidth=2.2, label="Total")
    plt.plot(folio_sorted["month"], folio_sorted["equity_folios_crore"], marker="s", linewidth=1.8, label="Equity")
    plt.plot(folio_sorted["month"], folio_sorted["debt_folios_crore"], marker="^", linewidth=1.5, label="Debt")
    plt.plot(folio_sorted["month"], folio_sorted["hybrid_folios_crore"], marker="d", linewidth=1.5, label="Hybrid")
    plt.title("Mutual Fund Industry Folio Count Growth (Crore)")
    plt.xlabel("Month")
    plt.ylabel("Folios (Crore)")
    plt.xticks(rotation=45)
    plt.legend()
    save_fig("09_folio_count_growth.png")

    # 10. Pairwise Return Correlation Matrix (Top 10 funds by AUM)
    top10_codes = perf.sort_values("aum_crore", ascending=False)["amfi_code"].head(10).tolist()
    nav_top = nav[nav["amfi_code"].isin(top10_codes)].pivot(index="date", columns="amfi_code", values="daily_return_pct")
    name_map = dict(zip(fund["amfi_code"], fund["scheme_name"].str.slice(0, 20)))
    nav_top = nav_top.rename(columns=name_map)
    corr = nav_top.corr()
    plt.figure(figsize=(11, 8))
    sns.heatmap(corr, annot=True, fmt=".2f", cmap="coolwarm", vmin=-1, vmax=1, linewidths=0.4)
    plt.title("Pairwise Daily Return Correlation (Top 10 Funds by AUM)")
    save_fig("10_return_correlation_matrix.png")

    # 11. Portfolio Sector Allocation (Donut Chart)
    sector_w = port.groupby("sector")["weight_pct"].sum().sort_values(ascending=False)
    top_sec = sector_w.head(8)
    other_sum = sector_w.iloc[8:].sum()
    if other_sum > 0:
        top_sec = pd.concat([top_sec, pd.Series({"Others": other_sum})])
    plt.figure(figsize=(8, 8))
    plt.pie(top_sec.values, labels=top_sec.index, autopct="%1.1f%%", startangle=140, wedgeprops={"width": 0.45})
    plt.title("Equity Portfolio Sector Allocation")
    save_fig("11_portfolio_sector_donut.png")

    # 12. Risk vs Return Scatter (3Y Return vs Annualized Std Dev)
    plt.figure(figsize=(10, 6))
    sns.scatterplot(
        data=perf,
        x="std_dev_ann_pct",
        y="return_3yr_pct",
        hue="category",
        size="aum_crore",
        sizes=(40, 500),
        alpha=0.8,
    )
    plt.title("Risk vs Return Profile (3Y CAGR vs Annualized Std Dev)")
    plt.xlabel("Annualized Volatility / Std Dev (%)")
    plt.ylabel("3-Year CAGR Return (%)")
    save_fig("12_risk_vs_return_scatter.png")

    # 13. Expense Ratio Distribution by Plan (Direct vs Regular)
    plt.figure(figsize=(8, 5))
    sns.boxplot(data=fund, x="plan", y="expense_ratio_pct", hue="category")
    plt.title("Expense Ratio (%) by Plan and Category")
    plt.xlabel("Plan")
    plt.ylabel("Expense Ratio (%)")
    save_fig("13_expense_ratio_by_plan.png")

    # 14. Transaction Type Split (SIP vs Lumpsum vs Redemption)
    tx_split = tx.groupby("transaction_type")["amount_inr"].sum() / 1e7
    plt.figure(figsize=(7, 5))
    tx_split.plot(kind="bar", color=["#1f77b4", "#2ca02c", "#d62728"])
    plt.title("Total Transaction Value by Type (Rs. Crore)")
    plt.xlabel("Transaction Type")
    plt.ylabel("Total Amount (Rs. Crore)")
    plt.xticks(rotation=0)
    save_fig("14_transaction_type_value.png")

    # 15. Payment Mode Share
    pay_counts = tx["payment_mode"].value_counts()
    plt.figure(figsize=(7, 5))
    sns.barplot(x=pay_counts.index, y=pay_counts.values, hue=pay_counts.index, legend=False)
    plt.title("Transactions by Payment Mode")
    plt.xlabel("Payment Mode")
    plt.ylabel("Transaction Count")
    save_fig("15_payment_mode_distribution.png")

    print("\n[DONE] All 15 EDA charts saved to reports/charts/")


if __name__ == "__main__":
    main()