# Executive Sales Data Analysis Report

**Dataset Period:** 2024-01-01 to 2026-12-28  
**Tools:** Python, Pandas, NumPy, Matplotlib, Excel, Power BI

---

## 1. Data Quality & Cleaning Audit
- **Raw Records:** 5,235 rows × 21 columns
- **Exact Duplicates Removed:** 35
- **Missing Values Imputed:** 68 cells across `Region, Sales_Rep, Discount, Payment_Method`
- **Text Standardization:** Trimmed whitespace & fixed casing anomalies in `Category` and `City`
- **Final Cleaned Dataset:** 5,200 rows × 34 columns (`0` missing values)

---

## 2. Headline KPIs
| Metric | Value |
| --- | --- |
| Total Revenue | **$6,940,102.96** |
| Total Profit | **$2,169,753.56** |
| Overall Profit Margin | **31.26%** |
| Total Orders | **5,200** |
| Unique Customers | **627** |
| Total Units Sold | **24,180** |
| Average Order Value (AOV) | **$1,334.64** |
| Loss-Making Orders | **17 (0.33%)** |

---

## 3. Multi-Year Growth Performance
| Year | Revenue | Profit | Orders | Profit Margin | YoY Growth |
| --- | ---: | ---: | ---: | ---: | ---: |
| 2024 | $2,135,520.06 | $665,354.53 | 1,518 | 31.16% | — |
| 2025 | $2,259,814.80 | $700,696.31 | 1,755 | 31.01% | +5.82% |
| 2026 | $2,544,768.10 | $803,702.72 | 1,927 | 31.58% | +12.61% |

---

## 4. Statistical Insights (NumPy)
- **Order Revenue Distribution:** Mean `$1,334.64`, Median `$498.53`, Std Dev `$2,345.52`, P90 `$3,208.42`
- **Outliers Detected:** `525` IQR revenue outliers; `120` Z-score (|z| > 3) profit outliers
- **Discount ↔ Profit Correlation:** `-0.090` (negative — heavy discounting significantly erodes margin)
- **Quantity ↔ Revenue Correlation:** `+0.440`

### Discount Tier Impact
| Discount Band | Orders | Revenue | Profit | Profit Margin | Loss Orders |
| --- | ---: | ---: | ---: | ---: | ---: |
| 0% (Full Price) | 1,501 | $1,511,333.43 | $596,197.77 | 39.45% | 0 |
| 1%–10% | 1,901 | $2,802,483.29 | $947,846.92 | 33.82% | 0 |
| 11%–20% | 1,356 | $2,146,671.30 | $554,988.45 | 25.85% | 0 |
| >20% (Deep) | 442 | $479,614.94 | $70,720.42 | 14.75% | 17 |

---

## 5. Key Business Highlights & Recommendations
- **Top Category by Revenue:** Technology
- **Top Region by Revenue:** North America
- **Most Profitable Product:** NovaPhone 15 Pro
- **Top Sales Representative:** Marcus Reed
- **RFM Segmentation:** `136` Champions vs. `84` At-Risk customers

### Actionable Recommendations
1. **Cap Deep Discounts (>20%):** Orders with >20% discounts drive disproportionately high loss-making counts. Introduce approval gates for discounts above 15%.
2. **Double Down on High-Margin Accessories & Smart Home:** Bundle high-margin accessories with flagship laptops/phones to raise overall margin %.
3. **Retention Campaign for At-Risk Customers:** Target the `84` At-Risk customers with tailored win-back offers prior to Q4 peak season.
4. **Replicate Top-Region Playbook:** Expand Q4 inventory and top-performing rep strategies from **North America** into Latin America and Asia-Pacific.

---

## 6. 6-Month Revenue Forecast (NumPy Trend + Seasonality)
- **Monthly Linear Trend Slope:** +$2,543.66/month
- **In-Sample MAPE:** 10.74% | **RMSE:** $26,437.62
- **Projected H1 2027 Total Revenue:** **$1,302,066.56**

| Month | Forecast Revenue | 80% Prediction Band |
| --- | ---: | ---: |
| 2027-01 | $226,141.87 | $192,301.71 – $259,982.03 |
| 2027-02 | $132,955.63 | $99,115.48 – $166,795.79 |
| 2027-03 | $234,504.36 | $200,664.20 – $268,344.51 |
| 2027-04 | $207,042.24 | $173,202.08 – $240,882.40 |
| 2027-05 | $240,830.08 | $206,989.92 – $274,670.24 |
| 2027-06 | $260,592.38 | $226,752.22 – $294,432.54 |

---

## 7. Generated Visualizations
- `outputs/charts/01_monthly_revenue_profit_trend.png`
- `outputs/charts/02_category_subcategory_performance.png`
- `outputs/charts/03_regional_performance.png`
- `outputs/charts/04_discount_vs_profit_correlation.png`
- `outputs/charts/05_customer_segment_rfm.png`
- `outputs/charts/06_top_products_and_reps.png`
- `outputs/charts/07_seasonality_heatmap.png`
- `outputs/charts/08_sales_forecast.png`
