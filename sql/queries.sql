-- ============================================================================
-- Bluestock Mutual Fund Analytics Capstone — Day 2 Analytical Queries
-- Database: data/db/bluestock_mf.db (SQLite)
-- ============================================================================

-- 1. Top 5 funds by AUM (Rs. crore)
SELECT
    p.amfi_code,
    p.scheme_name,
    p.fund_house,
    p.category,
    p.aum_crore,
    p.return_3yr_pct,
    p.sharpe_ratio
FROM fact_performance p
ORDER BY p.aum_crore DESC
LIMIT 5;


-- 2. Average NAV per month (across all schemes, chronological)
SELECT
    strftime('%Y-%m', date) AS year_month,
    ROUND(AVG(nav), 4) AS avg_nav,
    ROUND(MIN(nav), 4) AS min_nav,
    ROUND(MAX(nav), 4) AS max_nav,
    COUNT(*) AS nav_records
FROM fact_nav
GROUP BY year_month
ORDER BY year_month;


-- 3. SIP Inflow YoY growth (from industry monthly SIP table)
SELECT
    month,
    sip_inflow_crore,
    active_sip_accounts_crore,
    sip_aum_lakh_crore,
    ROUND(yoy_growth_pct, 2) AS yoy_growth_pct
FROM fact_sip_industry
WHERE yoy_growth_pct IS NOT NULL
ORDER BY month;


-- 4. Transactions by state (total amount, count, and average ticket size)
SELECT
    state,
    COUNT(*) AS tx_count,
    SUM(amount_inr) AS total_amount_inr,
    ROUND(AVG(amount_inr), 2) AS avg_amount_inr
FROM fact_transactions
GROUP BY state
ORDER BY total_amount_inr DESC;


-- 5. Funds with expense_ratio_pct < 1%
SELECT
    f.amfi_code,
    f.scheme_name,
    f.fund_house,
    f.category,
    f.sub_category,
    f.plan,
    f.expense_ratio_pct,
    p.return_3yr_pct
FROM dim_fund f
LEFT JOIN fact_performance p ON f.amfi_code = p.amfi_code
WHERE f.expense_ratio_pct < 1.0
ORDER BY f.expense_ratio_pct ASC;


-- 6. Net inflows (SIP + Lumpsum - Redemption) by transaction month
SELECT
    strftime('%Y-%m', transaction_date) AS year_month,
    SUM(CASE WHEN transaction_type = 'SIP' THEN amount_inr ELSE 0 END) AS sip_inr,
    SUM(CASE WHEN transaction_type = 'Lumpsum' THEN amount_inr ELSE 0 END) AS lumpsum_inr,
    SUM(CASE WHEN transaction_type = 'Redemption' THEN amount_inr ELSE 0 END) AS redemption_inr,
    SUM(
        CASE
            WHEN transaction_type IN ('SIP', 'Lumpsum') THEN amount_inr
            WHEN transaction_type = 'Redemption' THEN -amount_inr
            ELSE 0
        END
    ) AS net_inflow_inr
FROM fact_transactions
GROUP BY year_month
ORDER BY year_month;


-- 7. Top 10 equity holdings by total market value (Rs. crore)
SELECT
    stock_symbol,
    stock_name,
    sector,
    ROUND(SUM(market_value_cr), 2) AS total_market_value_cr,
    COUNT(DISTINCT amfi_code) AS held_by_funds
FROM fact_portfolio
GROUP BY stock_symbol, stock_name, sector
ORDER BY total_market_value_cr DESC
LIMIT 10;


-- 8. Category-level risk-return summary
SELECT
    f.category,
    f.sub_category,
    COUNT(*) AS scheme_count,
    ROUND(AVG(p.return_3yr_pct), 2) AS avg_return_3yr_pct,
    ROUND(AVG(p.sharpe_ratio), 2) AS avg_sharpe_ratio,
    ROUND(AVG(p.alpha), 2) AS avg_alpha,
    ROUND(AVG(p.max_drawdown_pct), 2) AS avg_max_drawdown_pct
FROM dim_fund f
JOIN fact_performance p ON f.amfi_code = p.amfi_code
GROUP BY f.category, f.sub_category
ORDER BY avg_return_3yr_pct DESC;


-- 9. KYC Verified vs. Pending transaction breakdown
SELECT
    kyc_status,
    COUNT(*) AS tx_count,
    COUNT(DISTINCT investor_id) AS unique_investors,
    SUM(amount_inr) AS total_amount_inr,
    ROUND(AVG(amount_inr), 2) AS avg_amount_inr
FROM fact_transactions
GROUP BY kyc_status;


-- 10. Top 10 fund houses by latest reported AUM (Rs. lakh crore)
SELECT
    date,
    fund_house,
    aum_lakh_crore,
    aum_crore,
    num_schemes
FROM fact_aum
WHERE date = (SELECT MAX(date) FROM fact_aum)
ORDER BY aum_lakh_crore DESC;