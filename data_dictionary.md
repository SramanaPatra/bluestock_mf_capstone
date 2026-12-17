# Bluestock Mutual Fund Analytics — Data Dictionary

Database: `data/db/bluestock_mf.db` (SQLite)

## 1. `dim_fund` (Source: `01_fund_master.csv`, 40 rows)
| Column | Type | Description |
|---|---|---|
| `amfi_code` | TEXT (PK) | Unique AMFI scheme code |
| `fund_house` | TEXT | Asset Management Company (AMC) name |
| `scheme_name` | TEXT | Full official AMFI scheme name |
| `category` | TEXT | Broad category (`Equity`, `Debt`) |
| `sub_category` | TEXT | Sub-category (`Large Cap`, `Mid Cap`, `Small Cap`, `ELSS`, `Liquid`, etc.) |
| `plan` | TEXT | `Direct` or `Regular` |
| `launch_date` | DATE | Fund launch date (`YYYY-MM-DD`) |
| `benchmark` | TEXT | Official benchmark index |
| `expense_ratio_pct` | REAL | Annual expense ratio (%) |
| `exit_load_pct` | REAL | Exit load (%) |
| `min_sip_amount` | INTEGER | Minimum SIP investment (INR) |
| `min_lumpsum_amount` | INTEGER | Minimum lumpsum investment (INR) |
| `fund_manager` | TEXT | Primary fund manager |
| `risk_category` | TEXT | SEBI riskometer category |
| `sebi_category_code` | TEXT | Internal SEBI category code |
| `expense_ratio_flag` | TEXT | Validation flag (`OK` if 0.1%–2.5%, else out of range) |

## 2. `dim_date` (Generated from `clean_nav_history.csv`, 1,150 rows)
| Column | Type | Description |
|---|---|---|
| `date_id` | TEXT (PK) | Date key (`YYYYMMDD`) |
| `date` | DATE (UNIQUE) | Calendar date (`YYYY-MM-DD`) |
| `year` | INTEGER | Calendar year |
| `month` | INTEGER | Month number (1–12) |
| `quarter` | INTEGER | Quarter number (1–4) |
| `is_weekday` | INTEGER | `1` for Mon–Fri, `0` for Sat–Sun |

## 3. `fact_nav` (Source: `02_nav_history.csv`, 46,000 rows)
| Column | Type | Description |
|---|---|---|
| `amfi_code` | TEXT (PK, FK) | References `dim_fund(amfi_code)` |
| `date` | DATE (PK, FK) | References `dim_date(date)` |
| `nav` | REAL | Net Asset Value in INR (forward-filled across holidays) |
| `daily_return_pct` | REAL | Daily percentage return derived from `nav` |

## 4. `fact_transactions` (Source: `08_investor_transactions.csv`, 32,778 rows)
| Column | Type | Description |
|---|---|---|
| `tx_id` | INTEGER (PK) | Surrogate transaction ID |
| `investor_id` | TEXT | Investor identifier (`INV000001`–`INV005000`) |
| `transaction_date` | DATE | Transaction date (`YYYY-MM-DD`) |
| `amfi_code` | TEXT (FK) | References `dim_fund(amfi_code)` |
| `transaction_type` | TEXT | Standardized type (`SIP`, `Lumpsum`, `Redemption`) |
| `amount_inr` | INTEGER | Transaction amount in INR (> 0) |
| `state` | TEXT | Investor state |
| `city` | TEXT | Investor city |
| `city_tier` | TEXT | `T30` (Top 30) or `B30` (Beyond Top 30) |
| `age_group` | TEXT | Investor age bracket |
| `gender` | TEXT | Investor gender |
| `annual_income_lakh` | REAL | Annual income in INR lakh |
| `payment_mode` | TEXT | `UPI`, `Net Banking`, `Mandate`, `Cheque` |
| `kyc_status` | TEXT | `Verified` or `Pending` |

## 5. `fact_performance` (Source: `07_scheme_performance.csv`, 40 rows)
| Column | Type | Description |
|---|---|---|
| `amfi_code` | TEXT (PK, FK) | References `dim_fund(amfi_code)` |
| `scheme_name`, `fund_house`, `category`, `plan` | TEXT | Scheme metadata |
| `return_1yr_pct`, `return_3yr_pct`, `return_5yr_pct` | REAL | 1yr absolute, 3yr & 5yr CAGR returns (%) |
| `benchmark_3yr_pct` | REAL | Benchmark 3yr CAGR (%) |
| `alpha`, `beta` | REAL | Excess return and market sensitivity |
| `sharpe_ratio`, `sortino_ratio` | REAL | Risk-adjusted return ratios |
| `std_dev_ann_pct` | REAL | Annualized standard deviation (%) |
| `max_drawdown_pct` | REAL | Worst peak-to-trough decline (%) |
| `aum_crore` | INTEGER | Scheme-level AUM in INR crore |
| `expense_ratio_pct` | REAL | Annual expense ratio (%) |
| `morningstar_rating` | INTEGER | 1–5 rating |
| `risk_grade` | TEXT | Risk grade |
| `negative_sharpe_flag` | INTEGER | `1` if `sharpe_ratio < 0`, else `0` |
| `expense_ratio_flag` | TEXT | Validation flag (`OK` if 0.1%–2.5%) |

## 6. `fact_portfolio` (Source: `09_portfolio_holdings.csv`, 322 rows)
| Column | Type | Description |
|---|---|---|
| `amfi_code` | TEXT (FK) | References `dim_fund(amfi_code)` |
| `stock_symbol`, `stock_name` | TEXT | Equity ticker and company name |
| `sector` | TEXT | Sector classification |
| `weight_pct` | REAL | Portfolio weight (%) |
| `market_value_cr` | REAL | Holding market value (INR crore) |
| `current_price_inr` | REAL | Share price (INR) |
| `portfolio_date` | DATE | Portfolio snapshot date (`YYYY-MM-DD`) |

## 7. `fact_aum` (Source: `03_aum_by_fund_house.csv`, 90 rows)
| Column | Type | Description |
|---|---|---|
| `date` | DATE | Quarter-end date (`YYYY-MM-DD`) |
| `fund_house` | TEXT | AMC name |
| `aum_lakh_crore` | REAL | AUM in INR lakh crore |
| `aum_crore` | INTEGER | AUM in INR crore |
| `num_schemes` | INTEGER | Number of schemes managed |

## 8. `fact_sip_industry` (Source: `04_monthly_sip_inflows.csv`, 48 rows)
| Column | Type | Description |
|---|---|---|
| `month` | TEXT (PK) | Year-month (`YYYY-MM`) |
| `sip_inflow_crore` | INTEGER | Monthly SIP inflow (INR crore) |
| `active_sip_accounts_crore` | REAL | Active SIP accounts (crore) |
| `new_sip_accounts_lakh` | REAL | New SIP registrations (lakh) |
| `sip_aum_lakh_crore` | REAL | Total SIP AUM (INR lakh crore) |
| `yoy_growth_pct` | REAL | Year-over-year SIP inflow growth (%) |