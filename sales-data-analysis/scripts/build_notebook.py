"""
Create a ready-to-run Jupyter Notebook (`Sales_Data_Analysis.ipynb`)
demonstrating the Pandas, NumPy, and Matplotlib workflow interactively.
"""

import json
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
NB_PATH = BASE_DIR / "Sales_Data_Analysis.ipynb"


def md_cell(source: str) -> dict:
    return {
        "cell_type": "markdown",
        "metadata": {},
        "source": [line + "\n" for line in source.strip().splitlines()],
    }


def code_cell(source: str) -> dict:
    return {
        "cell_type": "code",
        "execution_count": None,
        "metadata": {},
        "outputs": [],
        "source": [line + "\n" for line in source.strip().splitlines()],
    }


def main() -> None:
    cells = [
        md_cell("""# Sales Data Analysis Project
**Tools:** Python · Pandas · NumPy · Matplotlib · Excel · Power BI

This notebook walks through the end-to-end exploratory analysis:
1. Loading & auditing the raw dataset (`data/raw_sales_data.csv`)
2. Data cleaning & feature engineering with **Pandas**
3. Statistical profiling, correlation analysis & trend forecasting with **NumPy**
4. Business visualizations with **Matplotlib**
5. Next steps with the generated **Excel Dashboard** and **Power BI Star Schema**"""),

        code_cell("""import numpy as np
import pandas as pd
import matplotlib.pyplot as plt

plt.rcParams['figure.figsize'] = (11, 5)
plt.rcParams['axes.grid'] = True
plt.rcParams['grid.alpha'] = 0.3

raw_df = pd.read_csv('data/raw_sales_data.csv')
print(f"Raw shape: {raw_df.shape}")
print(f"Duplicate rows: {raw_df.duplicated().sum()}")
print("\\nMissing values per column:")
print(raw_df.isna().sum()[raw_df.isna().sum() > 0])
raw_df.head()"""),

        md_cell("## 1. Data Cleaning & Feature Engineering (Pandas)"),

        code_cell("""df = raw_df.copy()

# Strip whitespace and standardize casing
for col in ['Category', 'City', 'Region', 'Sales_Rep', 'Payment_Method']:
    mask = df[col].notna()
    df.loc[mask, col] = df.loc[mask, col].astype(str).str.strip()
df['Category'] = df['Category'].str.title()
df['City'] = df['City'].str.title()

# Drop duplicates
df = df.drop_duplicates().reset_index(drop=True)

# Impute missing Region using Country mode
country_region = df.dropna(subset=['Region']).groupby('Country')['Region'].agg(lambda s: s.mode().iloc[0])
df['Region'] = df['Region'].fillna(df['Country'].map(country_region))

# Impute missing Sales_Rep using Region mode
reg_rep = df.dropna(subset=['Sales_Rep']).groupby('Region')['Sales_Rep'].agg(lambda s: s.mode().iloc[0])
df['Sales_Rep'] = df['Sales_Rep'].fillna(df['Region'].map(reg_rep))

# Impute missing Discount mathematically with NumPy
gross = df['Unit_Price'].to_numpy() * df['Quantity'].to_numpy()
implied_disc = np.round(np.clip(1.0 - df['Revenue'].to_numpy() / gross, 0, 0.5) / 0.05) * 0.05
disc = df['Discount'].to_numpy(copy=True)
disc[np.isnan(disc)] = implied_disc[np.isnan(disc)]
df['Discount'] = np.round(disc, 2)

# Impute missing Payment_Method using Channel mode
ch_pay = df.dropna(subset=['Payment_Method']).groupby('Channel')['Payment_Method'].agg(lambda s: s.mode().iloc[0])
df['Payment_Method'] = df['Payment_Method'].fillna(df['Channel'].map(ch_pay))

# Dates & engineered columns
df['Order_Date'] = pd.to_datetime(df['Order_Date'])
df['Ship_Date'] = pd.to_datetime(df['Ship_Date'])
df['Shipping_Days'] = (df['Ship_Date'] - df['Order_Date']).dt.days
df['Year'] = df['Order_Date'].dt.year
df['Year_Month'] = df['Order_Date'].dt.to_period('M').astype(str)
df['Profit_Margin_Pct'] = np.where(df['Revenue'] > 0, df['Profit'] / df['Revenue'] * 100, 0)

print(f"Cleaned shape: {df.shape} | Remaining nulls: {df.isna().sum().sum()}")"""),

        md_cell("## 2. Headline KPIs & NumPy Statistical Profiling"),

        code_cell("""rev = df['Revenue'].to_numpy()
prof = df['Profit'].to_numpy()
q1, q3 = np.percentile(rev, [25, 75])
iqr = q3 - q1

print(f"Total Revenue : ${df['Revenue'].sum():,.2f}")
print(f"Total Profit  : ${df['Profit'].sum():,.2f}")
print(f"Profit Margin : {df['Profit'].sum() / df['Revenue'].sum() * 100:.2f}%")
print(f"Total Orders  : {df['Order_ID'].nunique():,}")
print(f"AOV           : ${np.mean(rev):,.2f} (Median: ${np.median(rev):,.2f}, Std: ${np.std(rev, ddof=1):,.2f})")
print(f"IQR Outliers  : {int(np.sum(rev > q3 + 1.5 * iqr)):,}")
print(f"Corr(Discount, Profit): {np.corrcoef(df['Discount'], df['Profit'])[0, 1]:+.3f}")"""),

        md_cell("## 3. Revenue Trend & Category Breakdown (Matplotlib)"),

        code_cell("""monthly = df.groupby('Year_Month')[['Revenue', 'Profit']].sum().sort_index()
x = np.arange(len(monthly))
slope, intercept = np.polyfit(x, monthly['Revenue'].to_numpy(), 1)

fig, ax = plt.subplots(figsize=(12, 5))
ax.bar(monthly.index, monthly['Revenue'], color='#1B365D', alpha=0.8, label='Revenue')
ax.plot(monthly.index, slope * x + intercept, color='#E76F51', linestyle='--', linewidth=2, label='NumPy Trend')
ax.set_title('Monthly Revenue & Linear Trend (2024–2026)')
ax.set_ylabel('USD')
ax.tick_params(axis='x', rotation=60)
ax.legend()
plt.tight_layout()
plt.show()

df.groupby('Category')[['Revenue', 'Profit']].sum().sort_values('Revenue', ascending=False).plot(
    kind='bar', color=['#1B365D', '#00A6A6'], title='Revenue vs Profit by Category'
)
plt.xticks(rotation=15)
plt.ylabel('USD')
plt.tight_layout()
plt.show()"""),

        md_cell("""## 4. Discount Erosion & Next Steps
Run `python run_all.py` from the terminal to regenerate:
- All **8 publication-ready Matplotlib charts** in `outputs/charts/`
- The formula-driven **Excel dashboard** at `outputs/Sales_Analysis_Dashboard.xlsx`
- The **Power BI star schema** CSVs in `data/powerbi_star_schema/` + DAX/M/Theme files in `powerbi/`"""),

        code_cell("""df['Discount_Band'] = pd.cut(
    df['Discount'], bins=[-0.01, 0, 0.10, 0.20, 1.0],
    labels=['0% (Full Price)', '1%-10%', '11%-20%', '>20% (Deep)']
)
summary = df.groupby('Discount_Band', observed=False).agg(
    Orders=('Order_ID', 'nunique'),
    Revenue=('Revenue', 'sum'),
    Profit=('Profit', 'sum'),
    Loss_Orders=('Profit', lambda s: (s < 0).sum())
)
summary['Margin_Pct'] = summary['Profit'] / summary['Revenue'] * 100
summary"""),
    ]

    nb = {
        "cells": cells,
        "metadata": {
            "kernelspec": {
                "display_name": "Python 3",
                "language": "python",
                "name": "python3",
            },
            "language_info": {
                "name": "python",
                "version": "3.10",
            },
        },
        "nbformat": 4,
        "nbformat_minor": 5,
    }
    NB_PATH.write_text(json.dumps(nb, indent=2), encoding="utf-8")
    print(f"Created Jupyter notebook: {NB_PATH}")


if __name__ == "__main__":
    main()
