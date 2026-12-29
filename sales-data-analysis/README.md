# Sales Data Analysis Project (Python · Pandas · NumPy · Matplotlib · Excel · Power BI)

An end-to-end, portfolio-ready **Sales & Profitability Analytics** project demonstrating the full data analyst workflow — from messy raw data ingestion and statistical forecasting to interactive Excel and Power BI dashboards.

---

## Project Structure

```text
sales-data-analysis/
├── data/
│   ├── raw_sales_data.csv                 # 5,235 synthetic rows (2024–2026) w/ realistic nulls & dupes
│   ├── cleaned_sales_data.csv             # Cleaned, enriched dataset (5,200 rows, 0 nulls)
│   └── powerbi_star_schema/               # Ready-to-import Power BI star schema CSVs
│       ├── fact_sales.csv
│       ├── dim_date.csv
│       ├── dim_products.csv
│       └── dim_customers.csv
├── scripts/
│   ├── generate_data.py                   # Synthetic multi-year sales generator
│   ├── sales_analysis.py                  # Pandas cleaning, RFM, NumPy stats/forecast, 8 charts
│   ├── build_excel_dashboard.py           # openpyxl formula-driven Excel workbook builder
│   └── build_notebook.py                  # Builds Sales_Data_Analysis.ipynb
├── outputs/
│   ├── charts/                            # 8 high-DPI Matplotlib PNG charts
│   ├── Sales_Analysis_Dashboard.xlsx      # Multi-tab Excel dashboard with live formulas & charts
│   ├── analysis_summary.json              # Machine-readable KPI & model summary
│   └── executive_report.md                # Auto-generated executive insights report
├── powerbi/
│   ├── dax_measures.dax                   # Core KPI, YoY/MoM, Ranking & conditional DAX measures
│   ├── power_query_m_script.pq            # Power Query (M) cleaning reference script
│   ├── theme.json                         # Custom Power BI corporate color theme
│   └── POWERBI_DASHBOARD_GUIDE.md         # Step-by-step Power BI Desktop build guide
├── Sales_Data_Analysis.ipynb              # Interactive Jupyter Notebook
├── run_all.py                             # Runs the entire pipeline in one command
└── requirements.txt
```

---

## Tools & Capabilities Covered

| Tool | Role in This Project |
| --- | --- |
| **Python** | End-to-end pipeline orchestration & reproducible data generation |
| **Pandas** | Data auditing, deduplication, imputation, feature engineering, pivot tables, RFM segmentation |
| **NumPy** | Vectorized KPIs, percentiles/IQR & Z-score outlier detection, correlation matrix, linear trend + seasonal 6-month forecast |
| **Matplotlib** | 8 publication-quality charts (trend, category/sub-category, regional mix, discount erosion, correlation heatmap, RFM, leaderboard, seasonality heatmap, forecast band) |
| **Excel** | `Sales_Analysis_Dashboard.xlsx` with 6 styled sheets, live `SUMIFS`/`COUNTIFS`/`AVERAGE` formulas, conditional formatting heatmaps/data bars, and 3 native Excel charts |
| **Power BI** | Star-schema CSVs (`fact_sales`, `dim_date`, `dim_products`, `dim_customers`), DAX measures library, Power Query M script, JSON theme, and 3-page layout guide |

---

## Quick Start

```bash
pip install -r requirements.txt
python run_all.py
```

Or run the interactive notebook:
```bash
jupyter notebook Sales_Data_Analysis.ipynb
```

---

## Generated Outputs

1. **Matplotlib Charts (`outputs/charts/`):**
   - `01_monthly_revenue_profit_trend.png`
   - `02_category_subcategory_performance.png`
   - `03_regional_performance.png`
   - `04_discount_vs_profit_correlation.png`
   - `05_customer_segment_rfm.png`
   - `06_top_products_and_reps.png`
   - `07_seasonality_heatmap.png`
   - `08_sales_forecast.png`
2. **Executive Report:** `outputs/executive_report.md`
3. **Excel Dashboard:** Open `outputs/Sales_Analysis_Dashboard.xlsx` in Microsoft Excel or LibreOffice Calc (recalculates all live formulas automatically).
4. **Power BI Dashboard:** Follow `powerbi/POWERBI_DASHBOARD_GUIDE.md` to import the star schema, theme, and DAX measures into Power BI Desktop.
