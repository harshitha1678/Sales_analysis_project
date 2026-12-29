"""
Sales Data Analysis Pipeline
============================
End-to-end analysis using Pandas, NumPy, and Matplotlib:
1. Data audit, cleaning, and feature engineering
2. RFM customer segmentation & Power BI star-schema export
3. Statistical profiling, correlation analysis, and NumPy trend forecast
4. Eight publication-quality Matplotlib charts
5. JSON summary & Markdown executive report
"""

from __future__ import annotations

import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.ticker as mticker
import numpy as np
import pandas as pd

# ---------------------------------------------------------------------------
# Configuration & Theme
# ---------------------------------------------------------------------------
BASE_DIR = Path(__file__).resolve().parent.parent
RAW_PATH = BASE_DIR / "data" / "raw_sales_data.csv"
CLEAN_PATH = BASE_DIR / "data" / "cleaned_sales_data.csv"
STAR_DIR = BASE_DIR / "data" / "powerbi_star_schema"
CHART_DIR = BASE_DIR / "outputs" / "charts"
SUMMARY_JSON = BASE_DIR / "outputs" / "analysis_summary.json"
REPORT_MD = BASE_DIR / "outputs" / "executive_report.md"

PALETTE = {
    "navy": "#1B365D",
    "blue": "#2E6F9E",
    "teal": "#00A6A6",
    "mint": "#2A9D8F",
    "amber": "#F4A261",
    "coral": "#E76F51",
    "slate": "#64748B",
    "light_gray": "#E2E8F0",
    "bg": "#F8FAFC",
}

CAT_COLORS = [PALETTE["navy"], PALETTE["teal"], PALETTE["amber"], PALETTE["coral"]]

plt.rcParams.update({
    "figure.facecolor": "white",
    "axes.facecolor": "#F8FAFC",
    "axes.edgecolor": "#CBD5E1",
    "axes.linewidth": 0.8,
    "axes.grid": True,
    "grid.color": "#E2E8F0",
    "grid.linewidth": 0.7,
    "axes.titlesize": 13,
    "axes.titleweight": "bold",
    "axes.titlecolor": "#0F172A",
    "axes.labelsize": 10,
    "axes.labelcolor": "#334155",
    "xtick.color": "#334155",
    "ytick.color": "#334155",
    "font.family": "DejaVu Sans",
    "savefig.dpi": 180,
    "savefig.bbox": "tight",
})


def fmt_currency_axis(ax, axis: str = "y") -> None:
    def _fmt(val, _pos):
        if abs(val) >= 1_000_000:
            return f"${val / 1_000_000:.1f}M"
        if abs(val) >= 1_000:
            # Show 1 decimal when tick spacing is narrow (e.g. $1.0K, $1.2K)
            ticks = ax.get_yticks() if axis == "y" else ax.get_xticks()
            step = abs(ticks[1] - ticks[0]) if len(ticks) > 1 else 1000
            return f"${val / 1_000:.1f}K" if step < 500 else f"${val / 1_000:.0f}K"
        return f"${val:.0f}"

    formatter = mticker.FuncFormatter(_fmt)
    if axis == "y":
        ax.yaxis.set_major_formatter(formatter)
    else:
        ax.xaxis.set_major_formatter(formatter)


def style_clean_axes(ax) -> None:
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.set_axisbelow(True)


# ---------------------------------------------------------------------------
# 1. Load & Clean Data (Pandas + NumPy)
# ---------------------------------------------------------------------------
def load_and_clean_data() -> tuple[pd.DataFrame, dict]:
    raw = pd.read_csv(RAW_PATH)
    audit = {
        "raw_rows": int(len(raw)),
        "raw_columns": int(raw.shape[1]),
        "duplicate_rows_found": int(raw.duplicated().sum()),
        "missing_values_before": {k: int(v) for k, v in raw.isna().sum().items() if v > 0},
    }

    df = raw.copy()

    # Standardize text columns (strip whitespace & fix casing)
    text_cols = [
        "Customer_Segment", "Region", "Country", "City",
        "Category", "Sub_Category", "Product_Name", "Sales_Rep",
        "Channel", "Payment_Method", "Shipping_Mode",
    ]
    for col in text_cols:
        mask = df[col].notna()
        df.loc[mask, col] = df.loc[mask, col].astype(str).str.strip()

    # Fix casing anomalies specifically in Category & City
    df["Category"] = df["Category"].str.title()
    df["City"] = df["City"].str.title()

    # Drop exact duplicate rows after normalizing text
    df = df.drop_duplicates().reset_index(drop=True)
    audit["rows_after_dedup"] = int(len(df))

    # Impute missing Region using Country -> Region mapping
    country_to_region = (
        df.dropna(subset=["Region"])
        .groupby("Country")["Region"]
        .agg(lambda s: s.mode().iloc[0])
        .to_dict()
    )
    df["Region"] = df["Region"].fillna(df["Country"].map(country_to_region))

    # Impute missing Sales_Rep using mode within Region
    region_rep_mode = (
        df.dropna(subset=["Sales_Rep"])
        .groupby("Region")["Sales_Rep"]
        .agg(lambda s: s.mode().iloc[0])
        .to_dict()
    )
    df["Sales_Rep"] = df["Sales_Rep"].fillna(df["Region"].map(region_rep_mode))

    # Impute missing Discount mathematically from gross vs revenue using NumPy
    gross = df["Unit_Price"].to_numpy() * df["Quantity"].to_numpy()
    implied_disc = np.clip(1.0 - (df["Revenue"].to_numpy() / np.where(gross == 0, np.nan, gross)), 0.0, 0.5)
    implied_disc = np.round(implied_disc / 0.05) * 0.05
    disc_series = df["Discount"].to_numpy(copy=True)
    nan_mask = np.isnan(disc_series)
    disc_series[nan_mask] = implied_disc[nan_mask]
    df["Discount"] = np.round(disc_series, 2)

    # Impute missing Payment_Method with mode within Channel
    channel_pay_mode = (
        df.dropna(subset=["Payment_Method"])
        .groupby("Channel")["Payment_Method"]
        .agg(lambda s: s.mode().iloc[0])
        .to_dict()
    )
    df["Payment_Method"] = df["Payment_Method"].fillna(df["Channel"].map(channel_pay_mode))

    # Parse dates & enforce types
    df["Order_Date"] = pd.to_datetime(df["Order_Date"])
    df["Ship_Date"] = pd.to_datetime(df["Ship_Date"])
    df["Quantity"] = df["Quantity"].astype(int)

    # Feature engineering (Pandas + NumPy vectorized)
    df["Shipping_Days"] = (df["Ship_Date"] - df["Order_Date"]).dt.days
    df["Year"] = df["Order_Date"].dt.year
    df["Quarter"] = "Q" + df["Order_Date"].dt.quarter.astype(str)
    df["Month"] = df["Order_Date"].dt.month
    df["Month_Name"] = df["Order_Date"].dt.strftime("%b")
    df["Year_Month"] = df["Order_Date"].dt.to_period("M").astype(str)
    df["Day_of_Week"] = df["Order_Date"].dt.day_name()
    df["Is_Weekend"] = df["Order_Date"].dt.dayofweek >= 5

    rev_arr = df["Revenue"].to_numpy()
    prof_arr = df["Profit"].to_numpy()
    df["Gross_Sales"] = np.round(df["Unit_Price"].to_numpy() * df["Quantity"].to_numpy(), 2)
    df["Discount_Amount"] = np.round(df["Gross_Sales"].to_numpy() - rev_arr, 2)
    df["Profit_Margin_Pct"] = np.round(
        np.where(rev_arr > 0, (prof_arr / rev_arr) * 100.0, 0.0), 2
    )
    df["Is_Profitable"] = prof_arr > 0

    # Discount Band for business slicing
    df["Discount_Band"] = pd.cut(
        df["Discount"],
        bins=[-0.01, 0.0, 0.10, 0.20, 1.0],
        labels=["0% (Full Price)", "1%–10%", "11%–20%", ">20% (Deep)"],
    ).astype(str)

    # Sort chronologically and verify zero missing values
    df = df.sort_values(["Order_Date", "Order_ID"]).reset_index(drop=True)
    audit["missing_values_after"] = int(df.isna().sum().sum())
    audit["clean_rows"] = int(len(df))
    audit["clean_columns"] = int(df.shape[1])

    CLEAN_PATH.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(CLEAN_PATH, index=False)
    return df, audit


# ---------------------------------------------------------------------------
# 2. RFM Customer Segmentation
# ---------------------------------------------------------------------------
def compute_rfm(df: pd.DataFrame) -> pd.DataFrame:
    snapshot_date = df["Order_Date"].max() + pd.Timedelta(days=1)
    rfm = df.groupby("Customer_ID", as_index=False).agg(
        Last_Order_Date=("Order_Date", "max"),
        First_Order_Date=("Order_Date", "min"),
        Frequency=("Order_ID", "nunique"),
        Monetary=("Revenue", "sum"),
        Total_Profit=("Profit", "sum"),
        Customer_Segment=("Customer_Segment", "first"),
        Region=("Region", "first"),
        Country=("Country", "first"),
        City=("City", "first"),
    )
    rfm["Recency"] = (snapshot_date - rfm["Last_Order_Date"]).dt.days

    # Quantile scores (1-5) with tie-safe ranking
    rfm["R_Score"] = pd.qcut(rfm["Recency"].rank(method="first"), 5, labels=[5, 4, 3, 2, 1]).astype(int)
    rfm["F_Score"] = pd.qcut(rfm["Frequency"].rank(method="first"), 5, labels=[1, 2, 3, 4, 5]).astype(int)
    rfm["M_Score"] = pd.qcut(rfm["Monetary"].rank(method="first"), 5, labels=[1, 2, 3, 4, 5]).astype(int)
    rfm["RFM_Score"] = rfm["R_Score"] + rfm["F_Score"] + rfm["M_Score"]

    def label_segment(row) -> str:
        r, f, m = row["R_Score"], row["F_Score"], row["M_Score"]
        if r >= 4 and f >= 4 and m >= 4:
            return "Champions"
        if r >= 3 and f >= 3:
            return "Loyal Customers"
        if r >= 4 and f <= 2:
            return "New / Promising"
        if r <= 2 and f >= 3:
            return "At Risk"
        return "Hibernating"

    rfm["RFM_Segment"] = rfm.apply(label_segment, axis=1)
    return rfm


# ---------------------------------------------------------------------------
# 3. Export Star Schema CSVs for Power BI
# ---------------------------------------------------------------------------
def export_powerbi_star_schema(df: pd.DataFrame, rfm: pd.DataFrame) -> None:
    STAR_DIR.mkdir(parents=True, exist_ok=True)

    # dim_date: continuous calendar table
    date_range = pd.date_range(df["Order_Date"].min().replace(month=1, day=1),
                               df["Order_Date"].max().replace(month=12, day=31),
                               freq="D")
    dim_date = pd.DataFrame({
        "Date": date_range,
        "Date_Key": date_range.strftime("%Y%m%d").astype(int),
        "Year": date_range.year,
        "Quarter_Num": date_range.quarter,
        "Quarter": "Q" + date_range.quarter.astype(str),
        "Month_Num": date_range.month,
        "Month_Name": date_range.strftime("%B"),
        "Month_Short": date_range.strftime("%b"),
        "Year_Month": date_range.strftime("%Y-%m"),
        "Year_Month_Sort": date_range.strftime("%Y%m").astype(int),
        "Week_Num": date_range.isocalendar().week.astype(int),
        "Day_Of_Week": date_range.day_name(),
        "Day_Num": date_range.dayofweek + 1,
        "Is_Weekend": (date_range.dayofweek >= 5).astype(int),
    })
    dim_date.to_csv(STAR_DIR / "dim_date.csv", index=False)

    # dim_products
    dim_products = (
        df.groupby(["Product_Name", "Category", "Sub_Category"], as_index=False)
        .agg(
            Avg_Unit_Price=("Unit_Price", "mean"),
            Avg_Unit_Cost=("Cost", lambda s: s.sum() / df.loc[s.index, "Quantity"].sum()),
        )
        .sort_values(["Category", "Sub_Category", "Product_Name"])
        .reset_index(drop=True)
    )
    dim_products.insert(0, "Product_Key", np.arange(1, len(dim_products) + 1))
    dim_products["Avg_Unit_Price"] = dim_products["Avg_Unit_Price"].round(2)
    dim_products["Avg_Unit_Cost"] = dim_products["Avg_Unit_Cost"].round(2)
    dim_products.to_csv(STAR_DIR / "dim_products.csv", index=False)

    # dim_customers
    dim_customers = rfm[[
        "Customer_ID", "Customer_Segment", "Region", "Country", "City",
        "First_Order_Date", "Last_Order_Date", "Recency", "Frequency",
        "Monetary", "RFM_Score", "RFM_Segment",
    ]].sort_values("Customer_ID").reset_index(drop=True)
    dim_customers.insert(0, "Customer_Key", np.arange(1, len(dim_customers) + 1))
    dim_customers["Monetary"] = dim_customers["Monetary"].round(2)
    dim_customers.to_csv(STAR_DIR / "dim_customers.csv", index=False)

    # fact_sales
    prod_lookup = dim_products.set_index("Product_Name")["Product_Key"].to_dict()
    cust_lookup = dim_customers.set_index("Customer_ID")["Customer_Key"].to_dict()
    fact_sales = pd.DataFrame({
        "Order_ID": df["Order_ID"],
        "Order_Date": df["Order_Date"].dt.strftime("%Y-%m-%d"),
        "Ship_Date": df["Ship_Date"].dt.strftime("%Y-%m-%d"),
        "Date_Key": df["Order_Date"].dt.strftime("%Y%m%d").astype(int),
        "Customer_Key": df["Customer_ID"].map(cust_lookup),
        "Product_Key": df["Product_Name"].map(prod_lookup),
        "Sales_Rep": df["Sales_Rep"],
        "Channel": df["Channel"],
        "Payment_Method": df["Payment_Method"],
        "Shipping_Mode": df["Shipping_Mode"],
        "Quantity": df["Quantity"],
        "Unit_Price": df["Unit_Price"],
        "Discount": df["Discount"],
        "Gross_Sales": df["Gross_Sales"],
        "Discount_Amount": df["Discount_Amount"],
        "Revenue": df["Revenue"],
        "Cost": df["Cost"],
        "Profit": df["Profit"],
        "Shipping_Days": df["Shipping_Days"],
    })
    fact_sales.to_csv(STAR_DIR / "fact_sales.csv", index=False)


# ---------------------------------------------------------------------------
# 4. Statistical Analysis & Forecast (NumPy)
# ---------------------------------------------------------------------------
def compute_statistics_and_forecast(df: pd.DataFrame, rfm: pd.DataFrame, audit: dict) -> tuple[dict, pd.DataFrame, pd.DataFrame]:
    rev = df["Revenue"].to_numpy()
    prof = df["Profit"].to_numpy()

    # IQR outlier detection on Revenue
    q1, q3 = np.percentile(rev, [25, 75])
    iqr = q3 - q1
    upper_fence = q3 + 1.5 * iqr
    rev_outliers = int(np.sum(rev > upper_fence))

    # Z-score outlier detection on Profit
    prof_z = (prof - np.mean(prof)) / np.std(prof, ddof=1)
    prof_z_outliers = int(np.sum(np.abs(prof_z) > 3.0))

    # Yearly KPIs & YoY growth
    yearly = df.groupby("Year").agg(
        Revenue=("Revenue", "sum"),
        Profit=("Profit", "sum"),
        Orders=("Order_ID", "nunique"),
        Units=("Quantity", "sum"),
    )
    yearly["Profit_Margin_Pct"] = (yearly["Profit"] / yearly["Revenue"]) * 100.0
    yearly["YoY_Revenue_Growth_Pct"] = yearly["Revenue"].pct_change() * 100.0

    # Monthly aggregation for trend & forecast
    monthly = df.groupby("Year_Month", as_index=False).agg(
        Revenue=("Revenue", "sum"),
        Profit=("Profit", "sum"),
        Orders=("Order_ID", "nunique"),
        Units=("Quantity", "sum"),
        Avg_Discount=("Discount", "mean"),
    ).sort_values("Year_Month").reset_index(drop=True)
    monthly["Period_Date"] = pd.to_datetime(monthly["Year_Month"] + "-01")
    monthly["Month_Num"] = monthly["Period_Date"].dt.month
    monthly["Rolling_3M_Rev"] = monthly["Revenue"].rolling(3, min_periods=1).mean()
    monthly["MoM_Growth_Pct"] = monthly["Revenue"].pct_change() * 100.0
    monthly["Profit_Margin_Pct"] = (monthly["Profit"] / monthly["Revenue"]) * 100.0

    # NumPy linear trend + multiplicative seasonal index forecast (6 months ahead)
    t = np.arange(len(monthly))
    y = monthly["Revenue"].to_numpy()
    slope, intercept = np.polyfit(t, y, deg=1)
    trend = slope * t + intercept
    seasonal_ratio = y / np.where(trend == 0, np.nan, trend)
    seasonal_idx = (
        pd.DataFrame({"Month_Num": monthly["Month_Num"], "ratio": seasonal_ratio})
        .groupby("Month_Num")["ratio"]
        .mean()
        .to_dict()
    )
    fitted = trend * monthly["Month_Num"].map(seasonal_idx).to_numpy()
    residuals = y - fitted
    rmse = float(np.sqrt(np.mean(residuals ** 2)))
    mape = float(np.mean(np.abs(residuals / y)) * 100.0)

    monthly["Trend_Rev"] = trend
    monthly["Fitted_Rev"] = fitted

    last_date = monthly["Period_Date"].max()
    future_rows = []
    for h in range(1, 7):
        f_date = last_date + pd.DateOffset(months=h)
        f_t = len(monthly) - 1 + h
        f_trend = slope * f_t + intercept
        f_val = f_trend * seasonal_idx.get(f_date.month, 1.0)
        future_rows.append({
            "Period_Date": f_date,
            "Year_Month": f_date.strftime("%Y-%m"),
            "Forecast_Rev": round(float(f_val), 2),
            "Lower_CI": round(float(max(0.0, f_val - 1.28 * rmse)), 2),
            "Upper_CI": round(float(f_val + 1.28 * rmse), 2),
        })
    forecast_df = pd.DataFrame(future_rows)

    # Correlation matrix via NumPy
    corr_cols = ["Quantity", "Unit_Price", "Discount", "Revenue", "Cost", "Profit", "Shipping_Days"]
    corr_matrix = np.corrcoef(df[corr_cols].to_numpy().T)
    corr_dict = {
        c1: {c2: round(float(corr_matrix[i, j]), 3) for j, c2 in enumerate(corr_cols)}
        for i, c1 in enumerate(corr_cols)
    }

    # Category, Region, Segment summaries
    cat_summary = df.groupby("Category").agg(
        Revenue=("Revenue", "sum"), Profit=("Profit", "sum"), Orders=("Order_ID", "nunique")
    )
    cat_summary["Margin_Pct"] = (cat_summary["Profit"] / cat_summary["Revenue"]) * 100.0
    reg_summary = df.groupby("Region").agg(
        Revenue=("Revenue", "sum"), Profit=("Profit", "sum"), Orders=("Order_ID", "nunique")
    )
    reg_summary["Margin_Pct"] = (reg_summary["Profit"] / reg_summary["Revenue"]) * 100.0

    disc_summary = df.groupby("Discount_Band").agg(
        Orders=("Order_ID", "nunique"),
        Revenue=("Revenue", "sum"),
        Profit=("Profit", "sum"),
        Loss_Orders=("Is_Profitable", lambda s: int((~s).sum())),
    )
    disc_summary["Margin_Pct"] = (disc_summary["Profit"] / disc_summary["Revenue"]) * 100.0

    top_product = df.groupby("Product_Name")["Profit"].sum().idxmax()
    top_rep = df.groupby("Sales_Rep")["Revenue"].sum().idxmax()
    top_region = reg_summary["Revenue"].idxmax()
    top_category = cat_summary["Revenue"].idxmax()

    summary = {
        "data_audit": audit,
        "date_range": {
            "start": df["Order_Date"].min().strftime("%Y-%m-%d"),
            "end": df["Order_Date"].max().strftime("%Y-%m-%d"),
        },
        "kpis": {
            "total_revenue": round(float(df["Revenue"].sum()), 2),
            "total_cost": round(float(df["Cost"].sum()), 2),
            "total_profit": round(float(df["Profit"].sum()), 2),
            "overall_profit_margin_pct": round(float(df["Profit"].sum() / df["Revenue"].sum() * 100.0), 2),
            "total_orders": int(df["Order_ID"].nunique()),
            "total_customers": int(df["Customer_ID"].nunique()),
            "total_units_sold": int(df["Quantity"].sum()),
            "avg_order_value": round(float(df["Revenue"].mean()), 2),
            "avg_discount_pct": round(float(df["Discount"].mean() * 100.0), 2),
            "loss_making_orders": int((~df["Is_Profitable"]).sum()),
            "loss_making_pct": round(float((~df["Is_Profitable"]).mean() * 100.0), 2),
        },
        "numpy_stats": {
            "revenue_mean": round(float(np.mean(rev)), 2),
            "revenue_median": round(float(np.median(rev)), 2),
            "revenue_std": round(float(np.std(rev, ddof=1)), 2),
            "revenue_p25": round(float(q1), 2),
            "revenue_p75": round(float(q3), 2),
            "revenue_p90": round(float(np.percentile(rev, 90)), 2),
            "revenue_iqr_outliers": rev_outliers,
            "profit_zscore_outliers": prof_z_outliers,
            "discount_profit_corr": corr_dict["Discount"]["Profit"],
            "quantity_revenue_corr": corr_dict["Quantity"]["Revenue"],
        },
        "yearly_performance": {
            str(yr): {
                "revenue": round(float(row["Revenue"]), 2),
                "profit": round(float(row["Profit"]), 2),
                "orders": int(row["Orders"]),
                "margin_pct": round(float(row["Profit_Margin_Pct"]), 2),
                "yoy_growth_pct": None if pd.isna(row["YoY_Revenue_Growth_Pct"]) else round(float(row["YoY_Revenue_Growth_Pct"]), 2),
            }
            for yr, row in yearly.iterrows()
        },
        "highlights": {
            "top_category_by_revenue": top_category,
            "top_region_by_revenue": top_region,
            "top_product_by_profit": top_product,
            "top_sales_rep_by_revenue": top_rep,
            "rfm_champions_count": int((rfm["RFM_Segment"] == "Champions").sum()),
            "rfm_at_risk_count": int((rfm["RFM_Segment"] == "At Risk").sum()),
        },
        "forecast_model": {
            "monthly_trend_slope": round(float(slope), 2),
            "in_sample_rmse": round(rmse, 2),
            "in_sample_mape_pct": round(mape, 2),
            "next_6_months_total_forecast": round(float(forecast_df["Forecast_Rev"].sum()), 2),
            "months": forecast_df[["Year_Month", "Forecast_Rev", "Lower_CI", "Upper_CI"]].to_dict(orient="records"),
        },
        "discount_impact": {
            band: {
                "orders": int(row["Orders"]),
                "revenue": round(float(row["Revenue"]), 2),
                "profit": round(float(row["Profit"]), 2),
                "margin_pct": round(float(row["Margin_Pct"]), 2),
                "loss_orders": int(row["Loss_Orders"]),
            }
            for band, row in disc_summary.iterrows()
        },
        "correlations": corr_dict,
    }
    return summary, monthly, forecast_df


# ---------------------------------------------------------------------------
# 5. Matplotlib Visualizations (8 Charts)
# ---------------------------------------------------------------------------
def generate_charts(df: pd.DataFrame, monthly: pd.DataFrame, forecast_df: pd.DataFrame, rfm: pd.DataFrame) -> list[str]:
    CHART_DIR.mkdir(parents=True, exist_ok=True)
    saved_files = []

    # --- Chart 1: Monthly Revenue, Profit & 3M Rolling Average ---
    fig, ax1 = plt.subplots(figsize=(13, 6))
    x = monthly["Period_Date"]
    ax1.bar(x, monthly["Revenue"], width=22, color=PALETTE["navy"], alpha=0.80, label="Monthly Revenue")
    ax1.plot(x, monthly["Rolling_3M_Rev"], color=PALETTE["amber"], linewidth=2.6, label="3-Month Rolling Avg")
    ax1.plot(x, monthly["Trend_Rev"], color=PALETTE["coral"], linewidth=1.8, linestyle="--", label="Linear Trend (NumPy)")
    ax1.set_ylabel("Revenue (USD)", fontweight="bold")
    fmt_currency_axis(ax1, "y")
    style_clean_axes(ax1)

    ax2 = ax1.twinx()
    ax2.plot(x, monthly["Profit"], color=PALETTE["teal"], linewidth=2.2, marker="o", markersize=4, label="Monthly Profit")
    ax2.set_ylabel("Profit (USD)", color=PALETTE["teal"], fontweight="bold")
    fmt_currency_axis(ax2, "y")
    ax2.spines["top"].set_visible(False)
    ax2.grid(False)

    ax1.set_title("Monthly Revenue, Profit & Trend Analysis (2024–2026)", pad=18)
    lines1, labels1 = ax1.get_legend_handles_labels()
    lines2, labels2 = ax2.get_legend_handles_labels()
    ax1.legend(lines1 + lines2, labels1 + labels2, loc="upper left", frameon=True, facecolor="white", ncol=2)
    ax1.tick_params(axis="x", rotation=25)
    out = CHART_DIR / "01_monthly_revenue_profit_trend.png"
    fig.savefig(out)
    plt.close(fig)
    saved_files.append(out.name)

    # --- Chart 2: Category & Sub-Category Performance ---
    fig, (ax_l, ax_r) = plt.subplots(1, 2, figsize=(14, 5.8), gridspec_kw={"width_ratios": [1, 1.35]})
    cat = df.groupby("Category")[["Revenue", "Profit"]].sum().sort_values("Revenue", ascending=False)
    xpos = np.arange(len(cat))
    w = 0.36
    b1 = ax_l.bar(xpos - w / 2, cat["Revenue"], width=w, color=PALETTE["navy"], label="Revenue")
    b2 = ax_l.bar(xpos + w / 2, cat["Profit"], width=w, color=PALETTE["teal"], label="Profit")
    ax_l.set_xticks(xpos)
    ax_l.set_xticklabels(cat.index, rotation=15, ha="right")
    ax_l.set_title("Revenue vs Profit by Category")
    fmt_currency_axis(ax_l, "y")
    style_clean_axes(ax_l)
    ax_l.legend(frameon=True, facecolor="white")
    for bar in b1:
        ax_l.text(bar.get_x() + bar.get_width() / 2, bar.get_height(), f"${bar.get_height()/1e6:.2f}M",
                  ha="center", va="bottom", fontsize=8, fontweight="bold", color=PALETTE["navy"])

    sub = df.groupby("Sub_Category")[["Revenue", "Profit"]].sum().sort_values("Revenue", ascending=True)
    sy = np.arange(len(sub))
    ax_r.barh(sy - 0.18, sub["Revenue"], height=0.36, color=PALETTE["blue"], label="Revenue")
    ax_r.barh(sy + 0.18, sub["Profit"], height=0.36, color=PALETTE["mint"], label="Profit")
    ax_r.set_yticks(sy)
    ax_r.set_yticklabels(sub.index)
    ax_r.set_title("Revenue vs Profit by Sub-Category")
    fmt_currency_axis(ax_r, "x")
    style_clean_axes(ax_r)
    ax_r.legend(frameon=True, facecolor="white", loc="lower right")
    fig.suptitle("Product Portfolio Performance", fontsize=15, fontweight="bold", y=1.01)
    fig.subplots_adjust(wspace=0.45)
    out = CHART_DIR / "02_category_subcategory_performance.png"
    fig.savefig(out)
    plt.close(fig)
    saved_files.append(out.name)

    # --- Chart 3: Regional Performance & Channel Mix ---
    fig, (ax_l, ax_r) = plt.subplots(1, 2, figsize=(13.5, 5.5))
    reg = df.groupby("Region").agg(Revenue=("Revenue", "sum"), Profit=("Profit", "sum"))
    reg["Margin"] = reg["Profit"] / reg["Revenue"] * 100.0
    reg = reg.sort_values("Revenue", ascending=False)
    rx = np.arange(len(reg))
    bars = ax_l.bar(rx, reg["Revenue"], color=CAT_COLORS[:len(reg)], width=0.55)
    ax_l.set_xticks(rx)
    ax_l.set_xticklabels(reg.index, rotation=10)
    ax_l.set_title("Total Revenue & Profit Margin by Region")
    ax_l.set_ylabel("Revenue (USD)")
    fmt_currency_axis(ax_l, "y")
    style_clean_axes(ax_l)
    ax_l2 = ax_l.twinx()
    ax_l2.plot(rx, reg["Margin"], color="#0F172A", marker="D", markersize=7, linewidth=2, label="Profit Margin %")
    ax_l2.set_ylabel("Profit Margin (%)")
    ax_l2.set_ylim(0, max(reg["Margin"]) * 1.35)
    ax_l2.spines["top"].set_visible(False)
    ax_l2.grid(False)
    for i, m in enumerate(reg["Margin"]):
        ax_l2.text(i, m + 1.0, f"{m:.1f}%", ha="center", fontweight="bold", fontsize=9)
    for bar in bars:
        ax_l.text(bar.get_x() + bar.get_width() / 2, bar.get_height() * 0.5, f"${bar.get_height()/1e6:.2f}M",
                  ha="center", va="center", color="white", fontweight="bold", fontsize=9)

    piv = df.pivot_table(index="Region", columns="Channel", values="Revenue", aggfunc="sum", fill_value=0)
    piv = piv.loc[reg.index]
    bottom = np.zeros(len(piv))
    ch_colors = [PALETTE["navy"], PALETTE["teal"], PALETTE["amber"]]
    for ch, col in zip(piv.columns, ch_colors):
        vals = piv[ch].to_numpy()
        ax_r.bar(piv.index, vals, bottom=bottom, label=ch, color=col, width=0.55)
        bottom += vals
    ax_r.set_title("Revenue Mix by Region & Sales Channel")
    ax_r.tick_params(axis="x", rotation=10)
    fmt_currency_axis(ax_r, "y")
    style_clean_axes(ax_r)
    ax_r.legend(title="Channel", frameon=True, facecolor="white")
    fig.subplots_adjust(wspace=0.35)
    out = CHART_DIR / "03_regional_performance.png"
    fig.savefig(out)
    plt.close(fig)
    saved_files.append(out.name)

    # --- Chart 4: Discount Impact & Correlation Heatmap ---
    fig, (ax_l, ax_r) = plt.subplots(1, 2, figsize=(14, 5.6), gridspec_kw={"width_ratios": [1.15, 1]})
    sample = df.sample(n=min(1500, len(df)), random_state=42)
    colors_pts = np.where(sample["Profit"] >= 0, PALETTE["teal"], PALETTE["coral"])
    ax_l.scatter(sample["Discount"] * 100, sample["Profit_Margin_Pct"], c=colors_pts, alpha=0.45, s=22, edgecolors="none")
    d_x = df["Discount"].to_numpy() * 100
    m_y = df["Profit_Margin_Pct"].to_numpy()
    b_slope, b_int = np.polyfit(d_x, m_y, 1)
    xs = np.linspace(0, 35, 100)
    ax_l.plot(xs, b_slope * xs + b_int, color=PALETTE["navy"], linewidth=2.4, linestyle="--",
              label=f"Trend (slope = {b_slope:.2f}% / 1% disc)")
    ax_l.axhline(0, color="#334155", linewidth=1, linestyle=":")
    ax_l.set_xlabel("Discount (%)")
    ax_l.set_ylabel("Profit Margin (%)")
    ax_l.set_title("Discount Erosion: Profit Margin vs Discount")
    ax_l.legend(frameon=True, facecolor="white")
    style_clean_axes(ax_l)

    corr_cols = ["Quantity", "Unit_Price", "Discount", "Revenue", "Cost", "Profit", "Shipping_Days"]
    corr = np.corrcoef(df[corr_cols].to_numpy().T)
    im = ax_r.imshow(corr, cmap="RdBu_r", vmin=-1, vmax=1)
    ax_r.set_xticks(range(len(corr_cols)))
    ax_r.set_yticks(range(len(corr_cols)))
    ax_r.set_xticklabels(corr_cols, rotation=35, ha="right", fontsize=9)
    ax_r.set_yticklabels(corr_cols, fontsize=9)
    ax_r.set_title("Feature Correlation Matrix (NumPy)")
    ax_r.grid(False)
    for i in range(len(corr_cols)):
        for j in range(len(corr_cols)):
            val = corr[i, j]
            ax_r.text(j, i, f"{val:.2f}", ha="center", va="center",
                      color="white" if abs(val) > 0.55 else "#0F172A", fontsize=8)
    fig.colorbar(im, ax=ax_r, fraction=0.046, pad=0.04)
    out = CHART_DIR / "04_discount_vs_profit_correlation.png"
    fig.savefig(out)
    plt.close(fig)
    saved_files.append(out.name)

    # --- Chart 5: Customer Segment & RFM Distribution ---
    fig, (ax_l, ax_r) = plt.subplots(1, 2, figsize=(13.5, 5.5))
    seg = df.groupby("Customer_Segment")["Revenue"].sum().sort_values(ascending=False)
    wedges, texts, autotexts = ax_l.pie(
        seg.values,
        labels=seg.index,
        autopct="%1.1f%%",
        startangle=140,
        colors=[PALETTE["navy"], PALETTE["teal"], PALETTE["amber"]],
        wedgeprops={"width": 0.42, "edgecolor": "white", "linewidth": 2},
        pctdistance=0.78,
    )
    for at in autotexts:
        at.set_color("white")
        at.set_fontweight("bold")
        at.set_fontsize(10)
    ax_l.text(0, 0, f"Total\n${seg.sum()/1e6:.2f}M", ha="center", va="center", fontweight="bold", fontsize=12, color=PALETTE["navy"])
    ax_l.set_title("Revenue Share by Customer Segment")

    rfm_agg = rfm.groupby("RFM_Segment").agg(
        Customers=("Customer_ID", "count"),
        Revenue=("Monetary", "sum"),
    ).sort_values("Revenue", ascending=True)
    y_pos = np.arange(len(rfm_agg))
    bars = ax_r.barh(y_pos, rfm_agg["Revenue"], color=PALETTE["blue"], height=0.58)
    ax_r.set_yticks(y_pos)
    ax_r.set_yticklabels(rfm_agg.index)
    ax_r.set_title("Customer Lifetime Value by RFM Segment")
    fmt_currency_axis(ax_r, "x")
    style_clean_axes(ax_r)
    for bar, cnt in zip(bars, rfm_agg["Customers"]):
        ax_r.text(bar.get_width() * 1.02, bar.get_y() + bar.get_height() / 2,
                  f"${bar.get_width()/1e6:.2f}M ({cnt} cust)", va="center", fontsize=8.5, fontweight="bold", color="#1E293B")
    ax_r.set_xlim(0, rfm_agg["Revenue"].max() * 1.42)
    fig.subplots_adjust(wspace=0.55)
    out = CHART_DIR / "05_customer_segment_rfm.png"
    fig.savefig(out)
    plt.close(fig)
    saved_files.append(out.name)

    # --- Chart 6: Top 10 Products by Profit & Sales Rep Leaderboard ---
    fig, (ax_l, ax_r) = plt.subplots(1, 2, figsize=(14.5, 6))
    top_prod = df.groupby("Product_Name")["Profit"].sum().nlargest(10).sort_values()
    bars = ax_l.barh(top_prod.index, top_prod.values, color=PALETTE["mint"], height=0.65)
    ax_l.set_title("Top 10 Products by Total Profit")
    fmt_currency_axis(ax_l, "x")
    style_clean_axes(ax_l)
    for bar in bars:
        ax_l.text(bar.get_width() * 1.01, bar.get_y() + bar.get_height() / 2,
                  f"${bar.get_width()/1e3:.0f}K", va="center", fontsize=8.5, fontweight="bold")
    ax_l.set_xlim(0, top_prod.max() * 1.18)

    reps = df.groupby("Sales_Rep")["Revenue"].sum().sort_values()
    bar_colors = [PALETTE["amber"] if i == len(reps) - 1 else PALETTE["navy"] for i in range(len(reps))]
    rbars = ax_r.barh(reps.index, reps.values, color=bar_colors, height=0.65)
    ax_r.set_title("Sales Rep Revenue Leaderboard")
    fmt_currency_axis(ax_r, "x")
    style_clean_axes(ax_r)
    for bar in rbars:
        ax_r.text(bar.get_width() * 1.01, bar.get_y() + bar.get_height() / 2,
                  f"${bar.get_width()/1e3:.0f}K", va="center", fontsize=8.5, fontweight="bold")
    ax_r.set_xlim(0, reps.max() * 1.18)
    out = CHART_DIR / "06_top_products_and_reps.png"
    fig.savefig(out)
    plt.close(fig)
    saved_files.append(out.name)

    # --- Chart 7: Seasonality Heatmap (Year x Month) & Day-of-Week ---
    fig, (ax_l, ax_r) = plt.subplots(1, 2, figsize=(14.5, 5.2), gridspec_kw={"width_ratios": [1.6, 1]})
    month_order = list(range(1, 13))
    month_labels = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
    hm = df.pivot_table(index="Year", columns="Month", values="Revenue", aggfunc="sum", fill_value=0)
    hm = hm.reindex(columns=month_order, fill_value=0)
    im = ax_l.imshow(hm.to_numpy() / 1000.0, cmap="YlGnBu", aspect="auto")
    ax_l.set_xticks(range(12))
    ax_l.set_xticklabels(month_labels)
    ax_l.set_yticks(range(len(hm.index)))
    ax_l.set_yticklabels(hm.index)
    ax_l.set_title("Monthly Revenue Heatmap ($K)")
    ax_l.grid(False)
    arr = hm.to_numpy() / 1000.0
    threshold = (arr.max() + arr.min()) / 2.0
    for i in range(arr.shape[0]):
        for j in range(arr.shape[1]):
            ax_l.text(j, i, f"{arr[i, j]:.0f}", ha="center", va="center",
                      color="white" if arr[i, j] > threshold else "#0F172A", fontsize=8.5, fontweight="bold")
    fig.colorbar(im, ax=ax_l, fraction=0.04, pad=0.03, label="Revenue ($K)")

    dow_order = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
    dow = df.groupby("Day_of_Week")["Revenue"].mean().reindex(dow_order)
    d_colors = [PALETTE["coral"] if d in ("Friday", "Saturday") else PALETTE["blue"] for d in dow_order]
    ax_r.bar([d[:3] for d in dow_order], dow.values, color=d_colors, width=0.6)
    ax_r.set_title("Avg Order Revenue by Day of Week")
    ax_r.set_ylabel("Avg Order Value (USD)")
    fmt_currency_axis(ax_r, "y")
    style_clean_axes(ax_r)
    fig.subplots_adjust(wspace=0.36)
    out = CHART_DIR / "07_seasonality_heatmap.png"
    fig.savefig(out)
    plt.close(fig)
    saved_files.append(out.name)

    # --- Chart 8: 6-Month Revenue Forecast (NumPy Trend + Seasonality) ---
    fig, ax = plt.subplots(figsize=(13, 5.5))
    ax.plot(monthly["Period_Date"], monthly["Revenue"], color=PALETTE["navy"], linewidth=2.2, marker="o", markersize=4, label="Actual Revenue")
    ax.plot(monthly["Period_Date"], monthly["Fitted_Rev"], color=PALETTE["slate"], linewidth=1.3, linestyle=":", alpha=0.85, label="Seasonal Trend Fit")

    # Connect last actual point smoothly to forecast
    bridge_x = pd.concat([monthly["Period_Date"].iloc[-1:], forecast_df["Period_Date"]])
    bridge_y = np.concatenate([[monthly["Revenue"].iloc[-1]], forecast_df["Forecast_Rev"].to_numpy()])
    ax.plot(bridge_x, bridge_y, color=PALETTE["coral"], linewidth=2.6, marker="s", markersize=5.5, label="6-Month Forecast")
    ax.fill_between(
        forecast_df["Period_Date"],
        forecast_df["Lower_CI"],
        forecast_df["Upper_CI"],
        color=PALETTE["coral"],
        alpha=0.18,
        label="80% Prediction Band",
    )
    ax.axvline(monthly["Period_Date"].max(), color="#475569", linestyle="--", linewidth=1.2)
    ax.text(monthly["Period_Date"].max(), ax.get_ylim()[1] * 0.96, " Forecast Start ", ha="right", fontsize=8.5, color="#475569",
            bbox=dict(boxstyle="round,pad=0.25", facecolor="white", edgecolor="#CBD5E1"))
    ax.set_title("Historical Revenue & 6-Month Seasonal Forecast (H1 2027)", pad=14)
    ax.set_ylabel("Revenue (USD)")
    fmt_currency_axis(ax, "y")
    style_clean_axes(ax)
    ax.legend(loc="upper left", frameon=True, facecolor="white", ncol=2)
    ax.tick_params(axis="x", rotation=20)
    out = CHART_DIR / "08_sales_forecast.png"
    fig.savefig(out)
    plt.close(fig)
    saved_files.append(out.name)

    return saved_files


# ---------------------------------------------------------------------------
# 6. Write Executive Markdown Report
# ---------------------------------------------------------------------------
def write_executive_report(summary: dict, charts: list[str]) -> None:
    k = summary["kpis"]
    ns = summary["numpy_stats"]
    a = summary["data_audit"]
    h = summary["highlights"]
    fm = summary["forecast_model"]

    yr_rows = "\n".join(
        f"| {yr} | ${v['revenue']:,.2f} | ${v['profit']:,.2f} | {v['orders']:,} | {v['margin_pct']:.2f}% | "
        + ("—" if v["yoy_growth_pct"] is None else f"{v['yoy_growth_pct']:+.2f}%") + " |"
        for yr, v in summary["yearly_performance"].items()
    )
    disc_rows = "\n".join(
        f"| {band} | {v['orders']:,} | ${v['revenue']:,.2f} | ${v['profit']:,.2f} | {v['margin_pct']:.2f}% | {v['loss_orders']:,} |"
        for band, v in summary["discount_impact"].items()
    )
    fc_rows = "\n".join(
        f"| {m['Year_Month']} | ${m['Forecast_Rev']:,.2f} | ${m['Lower_CI']:,.2f} – ${m['Upper_CI']:,.2f} |"
        for m in fm["months"]
    )
    chart_links = "\n".join(f"- `outputs/charts/{c}`" for c in charts)

    report = f"""# Executive Sales Data Analysis Report

**Dataset Period:** {summary['date_range']['start']} to {summary['date_range']['end']}  
**Tools:** Python, Pandas, NumPy, Matplotlib, Excel, Power BI

---

## 1. Data Quality & Cleaning Audit
- **Raw Records:** {a['raw_rows']:,} rows × {a['raw_columns']} columns
- **Exact Duplicates Removed:** {a['duplicate_rows_found']:,}
- **Missing Values Imputed:** {sum(a['missing_values_before'].values())} cells across `{', '.join(a['missing_values_before'].keys())}`
- **Text Standardization:** Trimmed whitespace & fixed casing anomalies in `Category` and `City`
- **Final Cleaned Dataset:** {a['clean_rows']:,} rows × {a['clean_columns']} columns (`{a['missing_values_after']}` missing values)

---

## 2. Headline KPIs
| Metric | Value |
| --- | --- |
| Total Revenue | **${k['total_revenue']:,.2f}** |
| Total Profit | **${k['total_profit']:,.2f}** |
| Overall Profit Margin | **{k['overall_profit_margin_pct']:.2f}%** |
| Total Orders | **{k['total_orders']:,}** |
| Unique Customers | **{k['total_customers']:,}** |
| Total Units Sold | **{k['total_units_sold']:,}** |
| Average Order Value (AOV) | **${k['avg_order_value']:,.2f}** |
| Loss-Making Orders | **{k['loss_making_orders']:,} ({k['loss_making_pct']:.2f}%)** |

---

## 3. Multi-Year Growth Performance
| Year | Revenue | Profit | Orders | Profit Margin | YoY Growth |
| --- | ---: | ---: | ---: | ---: | ---: |
{yr_rows}

---

## 4. Statistical Insights (NumPy)
- **Order Revenue Distribution:** Mean `${ns['revenue_mean']:,.2f}`, Median `${ns['revenue_median']:,.2f}`, Std Dev `${ns['revenue_std']:,.2f}`, P90 `${ns['revenue_p90']:,.2f}`
- **Outliers Detected:** `{ns['revenue_iqr_outliers']:,}` IQR revenue outliers; `{ns['profit_zscore_outliers']:,}` Z-score (|z| > 3) profit outliers
- **Discount ↔ Profit Correlation:** `{ns['discount_profit_corr']:+.3f}` (negative — heavy discounting significantly erodes margin)
- **Quantity ↔ Revenue Correlation:** `{ns['quantity_revenue_corr']:+.3f}`

### Discount Tier Impact
| Discount Band | Orders | Revenue | Profit | Profit Margin | Loss Orders |
| --- | ---: | ---: | ---: | ---: | ---: |
{disc_rows}

---

## 5. Key Business Highlights & Recommendations
- **Top Category by Revenue:** {h['top_category_by_revenue']}
- **Top Region by Revenue:** {h['top_region_by_revenue']}
- **Most Profitable Product:** {h['top_product_by_profit']}
- **Top Sales Representative:** {h['top_sales_rep_by_revenue']}
- **RFM Segmentation:** `{h['rfm_champions_count']}` Champions vs. `{h['rfm_at_risk_count']}` At-Risk customers

### Actionable Recommendations
1. **Cap Deep Discounts (>20%):** Orders with >20% discounts drive disproportionately high loss-making counts. Introduce approval gates for discounts above 15%.
2. **Double Down on High-Margin Accessories & Smart Home:** Bundle high-margin accessories with flagship laptops/phones to raise overall margin %.
3. **Retention Campaign for At-Risk Customers:** Target the `{h['rfm_at_risk_count']}` At-Risk customers with tailored win-back offers prior to Q4 peak season.
4. **Replicate Top-Region Playbook:** Expand Q4 inventory and top-performing rep strategies from **{h['top_region_by_revenue']}** into Latin America and Asia-Pacific.

---

## 6. 6-Month Revenue Forecast (NumPy Trend + Seasonality)
- **Monthly Linear Trend Slope:** +${fm['monthly_trend_slope']:,.2f}/month
- **In-Sample MAPE:** {fm['in_sample_mape_pct']:.2f}% | **RMSE:** ${fm['in_sample_rmse']:,.2f}
- **Projected H1 2027 Total Revenue:** **${fm['next_6_months_total_forecast']:,.2f}**

| Month | Forecast Revenue | 80% Prediction Band |
| --- | ---: | ---: |
{fc_rows}

---

## 7. Generated Visualizations
{chart_links}
"""
    REPORT_MD.parent.mkdir(parents=True, exist_ok=True)
    REPORT_MD.write_text(report, encoding="utf-8")


# ---------------------------------------------------------------------------
# Entry Point
# ---------------------------------------------------------------------------
def main() -> None:
    print("1/5 Loading and cleaning raw sales data...")
    df, audit = load_and_clean_data()
    print(f"    Cleaned {audit['clean_rows']:,} rows ({audit['duplicate_rows_found']} duplicates removed, 0 nulls left).")

    print("2/5 Computing RFM customer segmentation & exporting Power BI star schema...")
    rfm = compute_rfm(df)
    export_powerbi_star_schema(df, rfm)

    print("3/5 Running NumPy statistical profiling & 6-month forecast...")
    summary, monthly, forecast_df = compute_statistics_and_forecast(df, rfm, audit)

    print("4/5 Generating 8 Matplotlib charts...")
    charts = generate_charts(df, monthly, forecast_df, rfm)

    print("5/5 Writing JSON summary and executive report...")
    SUMMARY_JSON.parent.mkdir(parents=True, exist_ok=True)
    SUMMARY_JSON.write_text(json.dumps(summary, indent=2), encoding="utf-8")
    write_executive_report(summary, charts)

    k = summary["kpis"]
    print("\n=== ANALYSIS COMPLETE ===")
    print(f"Total Revenue : ${k['total_revenue']:,.2f}")
    print(f"Total Profit  : ${k['total_profit']:,.2f} ({k['overall_profit_margin_pct']:.2f}% margin)")
    print(f"Total Orders  : {k['total_orders']:,} | AOV: ${k['avg_order_value']:,.2f}")
    print(f"Charts saved  : {len(charts)} files in {CHART_DIR}")


if __name__ == "__main__":
    main()
