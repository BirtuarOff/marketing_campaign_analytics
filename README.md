# 📊 Marketing Campaign Analytics

**End-to-end marketing analytics pipeline** — Python ETL, SQL KPI engine, RFM customer segmentation and an interactive BI dashboard, built the way a Marketing Data Analyst would ship it to production.

![Python](https://img.shields.io/badge/Python-3.10%2B-blue)
![SQL](https://img.shields.io/badge/SQL-SQLite-lightgrey)
![Plotly](https://img.shields.io/badge/Dashboard-Plotly-orange)
![License](https://img.shields.io/badge/License-MIT-green)

---

## 📌 Project Description

This project analyses a direct-marketing campaign dataset for a retail food company. It ingests the raw customer file, cleans and enriches it (feature engineering, outlier handling, RFM segmentation), loads it into a SQL database, computes all business KPIs **in pure SQL**, and renders a self-contained interactive HTML dashboard.

The design mirrors a real analytics stack: the SQL layer is portable to Postgres/BigQuery/Snowflake, and the dashboard requires no server — it opens in any browser.

## 💼 Business Problem

The marketing team has run six direct campaigns with uneven results and no clear view of:

1. **Which campaigns actually convert** — acceptance rates vary wildly and budget is being spread evenly.
2. **Who the high-value customers are** — there is no segmentation to target offers.
3. **Which channels and product categories drive revenue** — web, catalog and store performance has never been compared.
4. **Where discount spend is wasted** — deal purchases may be cannibalising full-price revenue in the wrong segments.

**Goal:** build a repeatable analytics pipeline that answers these questions and gives marketing a targeting playbook for the next campaign.

## 🗂️ Dataset

**Source:** [Customer Personality Analysis (Kaggle)](https://www.kaggle.com/datasets/imakash3011/customer-personality-analysis) — the classic iFood marketing dataset.

| Property | Value |
|---|---|
| Rows | ~2,240 customers |
| Format | Tab-separated CSV (`marketing_campaign.csv`) |
| Grain | One row per customer |

Key column groups:

- **Demographics:** `Year_Birth`, `Education`, `Marital_Status`, `Income`, `Kidhome`, `Teenhome`
- **Spend (last 2 years):** `MntWines`, `MntFruits`, `MntMeatProducts`, `MntFishProducts`, `MntSweetProducts`, `MntGoldProds`
- **Channels:** `NumWebPurchases`, `NumCatalogPurchases`, `NumStorePurchases`, `NumWebVisitsMonth`, `NumDealsPurchases`
- **Campaigns:** `AcceptedCmp1`–`AcceptedCmp5`, `Response` (last campaign), `Complain`
- **Engagement:** `Dt_Customer` (enrolment date), `Recency` (days since last purchase)

> 🧪 **No Kaggle account?** Run `python scripts/generate_sample_data.py` to create a statistically realistic synthetic dataset with the identical schema.

## 🏗️ Architecture

```
                ┌──────────────────────────────────────────────────────┐
                │                      main.py                         │
                └──────────────────────────────────────────────────────┘
                                        │
   ┌───────────┐   ┌────────────────┐  ▼  ┌──────────────┐   ┌─────────────────┐
   │  raw CSV  │──▶│  data_loader   │────▶│data_cleaning │──▶│ processed CSV   │
   │ (Kaggle)  │   │  + validation  │     │ + RFM engine │   │ data/processed/ │
   └───────────┘   └────────────────┘     └──────┬───────┘   └─────────────────┘
                                                 │
                                          ┌──────▼───────┐
                                          │   SQLite DB  │◀── sql/create_views.sql
                                          │  (database)  │
                                          └──────┬───────┘
                                                 │  sql/kpi_queries.sql
                                          ┌──────▼───────┐
                                          │  KPI engine  │──▶ reports/kpi_summary.csv
                                          │   (kpis.py)  │
                                          └──────┬───────┘
                                          ┌──────▼───────┐
                                          │  dashboard   │──▶ reports/dashboard.html
                                          │  (Plotly)    │──▶ reports/figures/*.html
                                          └──────────────┘
```

**Design principles:** single-responsibility modules, all business KPIs in SQL (warehouse-portable), configuration-driven paths, structured logging, defensive error handling.

## ⚙️ Installation

```bash
# 1. Clone
git clone https://github.com/<your-username>/marketing-campaign-analytics.git
cd marketing-campaign-analytics

# 2. Create a virtual environment
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate

# 3. Install dependencies
pip install -r requirements.txt

# 4. (Optional) environment overrides
cp .env.example .env
```

**Add the dataset** — either:

```bash
# Option A: real data — download marketing_campaign.csv from Kaggle, then
mv ~/Downloads/marketing_campaign.csv data/raw/

# Option B: synthetic sample data
python scripts/generate_sample_data.py
```

## 🚀 Usage

```bash
# Run the full pipeline
python main.py

# Custom configuration
python main.py --config config/config.yaml

# Run the test suite
pytest -q
```

Outputs:

| Artefact | Location |
|---|---|
| Interactive dashboard | `reports/dashboard.html` |
| Individual charts | `reports/figures/*.html` |
| KPI summary export | `reports/kpi_summary.csv` |
| Cleaned dataset | `data/processed/customers_clean.csv` |
| SQL database | `data/marketing.db` |
| Pipeline logs | `logs/pipeline.log` |

## 📁 Project Structure

```
marketing-campaign-analytics/
├── config/
│   └── config.yaml              # All paths & analytical parameters
├── data/
│   ├── raw/                     # Input dataset (git-ignored)
│   └── processed/               # Cleaned output (git-ignored)
├── logs/                        # Rotating pipeline logs (git-ignored)
├── reports/
│   ├── figures/                 # Individual chart exports
│   ├── dashboard.html           # Generated BI dashboard
│   └── kpi_summary.csv          # Headline KPI export
├── scripts/
│   └── generate_sample_data.py  # Synthetic dataset generator
├── sql/
│   ├── create_views.sql         # Indexes + analytical views (DDL)
│   └── kpi_queries.sql          # Named KPI queries
├── src/
│   ├── __init__.py
│   ├── config.py                # YAML + .env configuration loader
│   ├── logger.py                # Central logging setup
│   ├── utils.py                 # Reusable helpers (timing, formatting, IO)
│   ├── data_loader.py           # Extraction + schema validation
│   ├── data_cleaning.py         # Cleaning, feature engineering, RFM
│   ├── database.py              # SQLite layer + named-query parser
│   ├── kpis.py                  # SQL KPI orchestration
│   └── dashboard.py             # Plotly dashboard builder
├── tests/
│   └── test_pipeline.py         # Unit + integration tests
├── main.py                      # Pipeline entrypoint
├── requirements.txt
├── .env.example
├── .gitignore
├── LICENSE
└── README.md
```

## 📈 KPIs

All KPIs are computed in SQL (`sql/kpi_queries.sql`):

| KPI | Definition |
|---|---|
| **Total Revenue** | Sum of spend across all six product categories |
| **Avg Revenue per Customer** | Total revenue ÷ customer count |
| **Avg Order Value (AOV)** | Customer spend ÷ customer purchase count |
| **Campaign Acceptance Rate** | Acceptances ÷ audience, per campaign |
| **Last Campaign Response Rate** | Share of customers accepting the latest offer |
| **Channel Share** | Purchase distribution across Web / Catalog / Store |
| **Product Revenue Mix** | Revenue share by category (Wines, Meat, Gold…) |
| **RFM Segment Value** | Revenue, response rate and recency per segment |
| **Complaint Rate** | Share of customers filing a complaint (2 yrs) |
| **Discount Sensitivity** | Avg deal purchases by income segment |

## 🗃️ SQL

The SQL layer demonstrates production analytics patterns:

- **Long-format views** (`v_channel_purchases`, `v_product_spend`, `v_campaign_acceptance`) unpivot wide columns for BI-friendly querying.
- **Named-query files** — each KPI lives under a `-- name:` header and is parsed and executed by `src/kpis.py`, keeping SQL out of Python strings.
- **Indexes** on segment columns for fast grouped aggregation.

Example — RFM segment economics:

```sql
SELECT RFM_Segment,
       COUNT(*)                        AS customers,
       ROUND(SUM(TotalSpend), 2)       AS total_revenue,
       ROUND(100.0 * AVG(Response), 2) AS response_rate_pct
FROM customers
GROUP BY RFM_Segment
ORDER BY total_revenue DESC;
```

## 📊 Dashboard

`reports/dashboard.html` is a fully self-contained interactive dashboard:

- **KPI cards** — customers, revenue, AOV, response rates
- **Campaign acceptance** bar chart (which campaigns convert)
- **Channel share** donut (Web vs Catalog vs Store)
- **Product revenue** ranking
- **RFM segments** revenue-vs-response combo chart
- **Income segments** spend vs discount sensitivity
- **Age groups** channel-preference trends

All charts are Plotly-interactive (hover, zoom, export to PNG).

## ✅ Results — Business Insights

Findings on the original Kaggle dataset:

1. **Wines and meat dominate revenue** — together roughly ~75% of total spend; fruits and sweets are marginal categories.
2. **The store remains the leading channel by volume**, but catalog purchases skew heavily toward high-income, high-spend customers — the strongest premium channel.
3. **Campaign performance is highly uneven** — early campaigns (notably Campaign 2) convert at a fraction of later ones; the last campaign response rate (~15%) shows targeting is improving.
4. **Champions and Loyal RFM segments generate the large majority of revenue** while representing a minority of customers — retention spend here has the highest ROI.
5. **Discount sensitivity is inverted** — lower-income segments buy on deals far more often, while high-income customers barely react to discounts, suggesting premium offers (not coupons) for the top quartile.
6. **Households with children spend dramatically less** and rely more on deals — family-oriented bundles are an untapped opportunity.

### Recommendations

- Reallocate budget away from broad campaigns toward RFM-targeted offers (Champions/Loyal for premium, At-Risk for win-back).
- Push catalog marketing to the High income segment; keep discount codes for Low/Lower-Mid only.
- Test family bundle offers for customers with children to lift their below-average basket.
- Establish the last campaign's targeting approach as the new baseline and A/B test against it.

## 🖼️ Screenshots

> Replace the placeholders below with your own captures after running the pipeline.

| Dashboard Overview | Campaign Performance |
|---|---|
| ![Dashboard overview](docs/screenshots/dashboard_overview.png) | ![Campaign performance](docs/screenshots/campaign_performance.png) |

| RFM Segments | Channel Share |
|---|---|
| ![RFM segments](docs/screenshots/rfm_segments.png) | ![Channel share](docs/screenshots/channel_share.png) |

## 🔮 Future Work / Improvements

- **Predictive modelling** — train a classifier (logistic regression / XGBoost) to score campaign-response propensity per customer.
- **CLV modelling** — probabilistic lifetime-value estimation (BG/NBD + Gamma-Gamma).
- **Warehouse deployment** — swap SQLite for Postgres/BigQuery via a connection-string config; SQL is already portable.
- **Orchestration** — schedule with Airflow/Prefect; add data-quality checks (Great Expectations).
- **Live BI** — publish the model to Power BI / Tableau / Streamlit for stakeholder self-service.
- **Uplift modelling** — measure incremental campaign effect rather than raw response.
- **CI/CD** — GitHub Actions running `pytest` + `ruff` on every push.

## 📄 License

Released under the [MIT License](LICENSE).

---

*Built with Python 🐍 + SQL 🗃️ + Plotly 📊 — questions and PRs welcome.*
