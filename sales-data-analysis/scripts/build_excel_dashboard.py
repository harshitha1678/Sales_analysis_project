"""
Build Formula-Driven Excel Sales Dashboard Workbook
===================================================
Generates `outputs/Sales_Analysis_Dashboard.xlsx` using openpyxl:
- Executive_Dashboard   : Live KPI cards, formula summaries, and 3 native Excel charts
- Monthly_Summary       : Monthly Revenue, Profit, Margin, Orders, MoM Growth formulas
- Category_Region_Matrix: 2D SUMIFS matrix with conditional formatting heatmap
- Top_Products          : Ranked product performance table with data bars
- Cleaned_Sales_Data    : Full formatted dataset with AutoFilter & freeze panes
- Data_Dictionary       : Documentation of all columns and business definitions
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd
from openpyxl import Workbook
from openpyxl.chart import BarChart, LineChart, PieChart, Reference
from openpyxl.formatting.rule import ColorScaleRule, DataBarRule
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter

BASE_DIR = Path(__file__).resolve().parent.parent
CLEAN_PATH = BASE_DIR / "data" / "cleaned_sales_data.csv"
OUT_XLSX = BASE_DIR / "outputs" / "Sales_Analysis_Dashboard.xlsx"

# Theme Colors (matches Matplotlib & Power BI theme.json)
NAVY = "1B365D"
BLUE = "2E6F9E"
TEAL = "00A6A6"
AMBER = "F4A261"
CORAL = "E76F51"
LIGHT_BG = "F1F5F9"
ZEBRA = "F8FAFC"
BORDER_COLOR = "CBD5E1"
WHITE = "FFFFFF"
DARK_TEXT = "0F172A"
MUTED_TEXT = "475569"

THIN_SIDE = Side(style="thin", color=BORDER_COLOR)
MED_NAVY = Side(style="medium", color=NAVY)
CARD_BORDER = Border(left=THIN_SIDE, right=THIN_SIDE, top=MED_NAVY, bottom=THIN_SIDE)
GRID_BORDER = Border(left=THIN_SIDE, right=THIN_SIDE, top=THIN_SIDE, bottom=THIN_SIDE)

FMT_CURRENCY = "$#,##0"
FMT_CURRENCY_DEC = "$#,##0.00"
FMT_PCT = "0.0%"
FMT_INT = "#,##0"


def apply_title_banner(ws, title: str, subtitle: str, max_col: int) -> None:
    ws.merge_cells(start_row=1, start_column=1, end_row=1, end_column=max_col)
    ws.merge_cells(start_row=2, start_column=1, end_row=2, end_column=max_col)
    t_cell = ws.cell(row=1, column=1, value=title)
    t_cell.font = Font(name="Calibri", size=18, bold=True, color=WHITE)
    t_cell.fill = PatternFill("solid", fgColor=NAVY)
    t_cell.alignment = Alignment(horizontal="left", vertical="center", indent=1)
    ws.row_dimensions[1].height = 36

    s_cell = ws.cell(row=2, column=1, value=subtitle)
    s_cell.font = Font(name="Calibri", size=10, italic=True, color="E2E8F0")
    s_cell.fill = PatternFill("solid", fgColor=BLUE)
    s_cell.alignment = Alignment(horizontal="left", vertical="center", indent=1)
    ws.row_dimensions[2].height = 22


def style_table_header(ws, row: int, start_col: int, headers: list[str], fill_color: str = NAVY) -> None:
    for idx, text in enumerate(headers):
        cell = ws.cell(row=row, column=start_col + idx, value=text)
        cell.font = Font(name="Calibri", size=10, bold=True, color=WHITE)
        cell.fill = PatternFill("solid", fgColor=fill_color)
        cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        cell.border = GRID_BORDER
    ws.row_dimensions[row].height = 24


def auto_fit_columns(ws, min_width: int = 11, max_width: int = 34) -> None:
    for col_idx in range(1, ws.max_column + 1):
        letter = get_column_letter(col_idx)
        max_len = 0
        for row_idx in range(1, min(ws.max_row + 1, 200)):
            val = ws.cell(row=row_idx, column=col_idx).value
            if val is not None and not (isinstance(val, str) and val.startswith("=")):
                max_len = max(max_len, len(str(val)))
        ws.column_dimensions[letter].width = max(min_width, min(max_width, max_len + 3))


def main() -> None:
    df = pd.read_csv(CLEAN_PATH)
    df["Order_Date"] = pd.to_datetime(df["Order_Date"])
    df["Ship_Date"] = pd.to_datetime(df["Ship_Date"])

    wb = Workbook()
    # Create sheets in desired tab order
    ws_dash = wb.active
    ws_dash.title = "Executive_Dashboard"
    ws_monthly = wb.create_sheet("Monthly_Summary")
    ws_matrix = wb.create_sheet("Category_Region_Matrix")
    ws_prod = wb.create_sheet("Top_Products")
    ws_data = wb.create_sheet("Cleaned_Sales_Data")
    ws_dict = wb.create_sheet("Data_Dictionary")

    # Subtle tab colors
    ws_dash.sheet_properties.tabColor = NAVY
    ws_monthly.sheet_properties.tabColor = TEAL
    ws_matrix.sheet_properties.tabColor = BLUE
    ws_prod.sheet_properties.tabColor = AMBER
    ws_data.sheet_properties.tabColor = "64748B"
    ws_dict.sheet_properties.tabColor = "94A3B8"

    # ------------------------------------------------------------------
    # 1. Populate Cleaned_Sales_Data Sheet First (so we know exact ranges)
    # ------------------------------------------------------------------
    data_cols = [
        "Order_ID", "Order_Date", "Ship_Date", "Customer_ID", "Customer_Segment",
        "Region", "Country", "City", "Category", "Sub_Category", "Product_Name",
        "Sales_Rep", "Channel", "Quantity", "Unit_Price", "Discount",
        "Gross_Sales", "Discount_Amount", "Revenue", "Cost", "Profit",
        "Profit_Margin_Pct", "Payment_Method", "Shipping_Mode", "Shipping_Days",
        "Year", "Quarter", "Month", "Year_Month", "Discount_Band",
    ]
    df_out = df[data_cols].copy()
    col_letter = {name: get_column_letter(i + 1) for i, name in enumerate(data_cols)}
    last_data_row = len(df_out) + 1

    style_table_header(ws_data, row=1, start_col=1, headers=data_cols)
    for r_idx, row_vals in enumerate(df_out.itertuples(index=False, name=None), start=2):
        for c_idx, val in enumerate(row_vals, start=1):
            cell = ws_data.cell(row=r_idx, column=c_idx)
            if isinstance(val, pd.Timestamp):
                cell.value = val.to_pydatetime().date()
                cell.number_format = "yyyy-mm-dd"
            elif isinstance(val, (np.integer,)):
                cell.value = int(val)
            elif isinstance(val, (np.floating,)):
                cell.value = float(val)
            else:
                cell.value = val

    # Number formatting on numeric columns
    money_cols = ["Unit_Price", "Gross_Sales", "Discount_Amount", "Revenue", "Cost", "Profit"]
    for mc in money_cols:
        cl = col_letter[mc]
        for r in range(2, last_data_row + 1):
            ws_data[f"{cl}{r}"].number_format = FMT_CURRENCY_DEC
    for r in range(2, last_data_row + 1):
        ws_data[f"{col_letter['Discount']}{r}"].number_format = FMT_PCT
        ws_data[f"{col_letter['Quantity']}{r}"].number_format = FMT_INT
        ws_data[f"{col_letter['Profit_Margin_Pct']}{r}"].number_format = '0.0"%"'

    ws_data.auto_filter.ref = f"A1:{get_column_letter(len(data_cols))}{last_data_row}"
    ws_data.freeze_panes = "B2"
    ws_data.views.sheetView[0].showGridLines = True
    auto_fit_columns(ws_data, min_width=11, max_width=28)

    # Shorthand range helper for Excel formulas
    def dref(col_name: str) -> str:
        cl = col_letter[col_name]
        return f"Cleaned_Sales_Data!${cl}$2:${cl}${last_data_row}"

    # ------------------------------------------------------------------
    # 2. Monthly_Summary Sheet (Live SUMIFS / COUNTIFS formulas)
    # ------------------------------------------------------------------
    apply_title_banner(
        ws_monthly,
        "Monthly Sales & Profit Summary (2024–2026)",
        "All metrics calculated dynamically via SUMIFS, COUNTIFS, and growth formulas referencing Cleaned_Sales_Data",
        max_col=9,
    )
    m_headers = [
        "Year-Month", "Year", "Revenue", "Profit", "Profit Margin %",
        "Orders", "Units Sold", "Avg Order Value", "MoM Rev Growth %",
    ]
    style_table_header(ws_monthly, row=4, start_col=1, headers=m_headers)

    year_months = sorted(df_out["Year_Month"].unique())
    for i, ym in enumerate(year_months):
        r = 5 + i
        yr = int(ym.split("-")[0])
        ws_monthly.cell(row=r, column=1, value=ym).alignment = Alignment(horizontal="center")
        ws_monthly.cell(row=r, column=2, value=yr).alignment = Alignment(horizontal="center")

        c_rev = ws_monthly.cell(row=r, column=3, value=f'=SUMIFS({dref("Revenue")},{dref("Year_Month")},A{r})')
        c_prof = ws_monthly.cell(row=r, column=4, value=f'=SUMIFS({dref("Profit")},{dref("Year_Month")},A{r})')
        c_mar = ws_monthly.cell(row=r, column=5, value=f'=IF(C{r}>0,D{r}/C{r},0)')
        c_ord = ws_monthly.cell(row=r, column=6, value=f'=COUNTIFS({dref("Year_Month")},A{r})')
        c_uni = ws_monthly.cell(row=r, column=7, value=f'=SUMIFS({dref("Quantity")},{dref("Year_Month")},A{r})')
        c_aov = ws_monthly.cell(row=r, column=8, value=f'=IF(F{r}>0,C{r}/F{r},0)')
        c_mom = ws_monthly.cell(row=r, column=9, value="—" if i == 0 else f'=IF(C{r-1}>0,(C{r}-C{r-1})/C{r-1},0)')

        c_rev.number_format = FMT_CURRENCY
        c_prof.number_format = FMT_CURRENCY
        c_mar.number_format = FMT_PCT
        c_ord.number_format = FMT_INT
        c_uni.number_format = FMT_INT
        c_aov.number_format = FMT_CURRENCY_DEC
        if i > 0:
            c_mom.number_format = "+0.0%;-0.0%;0.0%"
        else:
            c_mom.alignment = Alignment(horizontal="center")

        fill = PatternFill("solid", fgColor=ZEBRA if i % 2 == 1 else WHITE)
        for col_i in range(1, 10):
            cell = ws_monthly.cell(row=r, column=col_i)
            cell.border = GRID_BORDER
            cell.fill = fill

    tot_m_row = 5 + len(year_months)
    ws_monthly.cell(row=tot_m_row, column=1, value="TOTAL").font = Font(bold=True, color=WHITE)
    ws_monthly.cell(row=tot_m_row, column=3, value=f"=SUM(C5:C{tot_m_row-1})").number_format = FMT_CURRENCY
    ws_monthly.cell(row=tot_m_row, column=4, value=f"=SUM(D5:D{tot_m_row-1})").number_format = FMT_CURRENCY
    ws_monthly.cell(row=tot_m_row, column=5, value=f"=IF(C{tot_m_row}>0,D{tot_m_row}/C{tot_m_row},0)").number_format = FMT_PCT
    ws_monthly.cell(row=tot_m_row, column=6, value=f"=SUM(F5:F{tot_m_row-1})").number_format = FMT_INT
    ws_monthly.cell(row=tot_m_row, column=7, value=f"=SUM(G5:G{tot_m_row-1})").number_format = FMT_INT
    ws_monthly.cell(row=tot_m_row, column=8, value=f"=IF(F{tot_m_row}>0,C{tot_m_row}/F{tot_m_row},0)").number_format = FMT_CURRENCY_DEC
    for col_i in range(1, 10):
        cell = ws_monthly.cell(row=tot_m_row, column=col_i)
        cell.fill = PatternFill("solid", fgColor=NAVY)
        cell.font = Font(bold=True, color=WHITE)
        cell.border = GRID_BORDER

    # Conditional formatting on Profit Margin & Revenue
    ws_monthly.conditional_formatting.add(
        f"E5:E{tot_m_row-1}",
        ColorScaleRule(start_type="min", start_color="FDE8E8", mid_type="percentile", mid_value=50, mid_color="FEF9C3", end_type="max", end_color="DCFCE7"),
    )
    ws_monthly.conditional_formatting.add(
        f"C5:C{tot_m_row-1}",
        DataBarRule(start_type="min", end_type="max", color=BLUE),
    )
    ws_monthly.freeze_panes = "B5"
    ws_monthly.views.sheetView[0].showGridLines = False
    auto_fit_columns(ws_monthly, min_width=13, max_width=22)

    # ------------------------------------------------------------------
    # 3. Category_Region_Matrix Sheet (2D SUMIFS Cross-Tab)
    # ------------------------------------------------------------------
    categories = sorted(df_out["Category"].unique())
    regions = sorted(df_out["Region"].unique())
    max_mat_col = 2 + len(regions)

    apply_title_banner(
        ws_matrix,
        "Category × Region Cross-Tab Matrix",
        "Dynamic 2D SUMIFS matrix showing Revenue & Profit concentration with heatmap conditional formatting",
        max_col=max_mat_col,
    )

    # Revenue Matrix
    ws_matrix.cell(row=4, column=1, value="Revenue by Category & Region (USD)").font = Font(size=12, bold=True, color=NAVY)
    style_table_header(ws_matrix, row=5, start_col=1, headers=["Category"] + regions + ["Total"])
    for idx, cat in enumerate(categories):
        r = 6 + idx
        ws_matrix.cell(row=r, column=1, value=cat).font = Font(bold=True, color=DARK_TEXT)
        ws_matrix.cell(row=r, column=1).border = GRID_BORDER
        for j, reg in enumerate(regions):
            c = ws_matrix.cell(
                row=r, column=2 + j,
                value=f'=SUMIFS({dref("Revenue")},{dref("Category")},$A{r},{dref("Region")},{get_column_letter(2+j)}$5)'
            )
            c.number_format = FMT_CURRENCY
            c.border = GRID_BORDER
        last_reg_col = get_column_letter(1 + len(regions))
        ct = ws_matrix.cell(row=r, column=max_mat_col, value=f"=SUM(B{r}:{last_reg_col}{r})")
        ct.number_format = FMT_CURRENCY
        ct.font = Font(bold=True)
        ct.fill = PatternFill("solid", fgColor=LIGHT_BG)
        ct.border = GRID_BORDER

    tot_r = 6 + len(categories)
    ws_matrix.cell(row=tot_r, column=1, value="Total").font = Font(bold=True, color=WHITE)
    ws_matrix.cell(row=tot_r, column=1).fill = PatternFill("solid", fgColor=NAVY)
    ws_matrix.cell(row=tot_r, column=1).border = GRID_BORDER
    for j in range(len(regions) + 1):
        cl = get_column_letter(2 + j)
        c = ws_matrix.cell(row=tot_r, column=2 + j, value=f"=SUM({cl}6:{cl}{tot_r-1})")
        c.number_format = FMT_CURRENCY
        c.font = Font(bold=True, color=WHITE)
        c.fill = PatternFill("solid", fgColor=NAVY)
        c.border = GRID_BORDER
    ws_matrix.conditional_formatting.add(
        f"B6:{get_column_letter(1+len(regions))}{tot_r-1}",
        ColorScaleRule(start_type="min", start_color="F1F5F9", end_type="max", end_color="00A6A6"),
    )

    # Profit Matrix
    p_start = tot_r + 3
    ws_matrix.cell(row=p_start - 1, column=1, value="Profit by Category & Region (USD)").font = Font(size=12, bold=True, color=NAVY)
    style_table_header(ws_matrix, row=p_start, start_col=1, headers=["Category"] + regions + ["Total"], fill_color=TEAL)
    for idx, cat in enumerate(categories):
        r = p_start + 1 + idx
        ws_matrix.cell(row=r, column=1, value=cat).font = Font(bold=True, color=DARK_TEXT)
        ws_matrix.cell(row=r, column=1).border = GRID_BORDER
        for j, reg in enumerate(regions):
            c = ws_matrix.cell(
                row=r, column=2 + j,
                value=f'=SUMIFS({dref("Profit")},{dref("Category")},$A{r},{dref("Region")},{get_column_letter(2+j)}${p_start})'
            )
            c.number_format = FMT_CURRENCY
            c.border = GRID_BORDER
        last_reg_col = get_column_letter(1 + len(regions))
        ct = ws_matrix.cell(row=r, column=max_mat_col, value=f"=SUM(B{r}:{last_reg_col}{r})")
        ct.number_format = FMT_CURRENCY
        ct.font = Font(bold=True)
        ct.fill = PatternFill("solid", fgColor=LIGHT_BG)
        ct.border = GRID_BORDER

    ptot_r = p_start + 1 + len(categories)
    ws_matrix.cell(row=ptot_r, column=1, value="Total").font = Font(bold=True, color=WHITE)
    ws_matrix.cell(row=ptot_r, column=1).fill = PatternFill("solid", fgColor=TEAL)
    ws_matrix.cell(row=ptot_r, column=1).border = GRID_BORDER
    for j in range(len(regions) + 1):
        cl = get_column_letter(2 + j)
        c = ws_matrix.cell(row=ptot_r, column=2 + j, value=f"=SUM({cl}{p_start+1}:{cl}{ptot_r-1})")
        c.number_format = FMT_CURRENCY
        c.font = Font(bold=True, color=WHITE)
        c.fill = PatternFill("solid", fgColor=TEAL)
        c.border = GRID_BORDER
    ws_matrix.conditional_formatting.add(
        f"B{p_start+1}:{get_column_letter(1+len(regions))}{ptot_r-1}",
        ColorScaleRule(start_type="min", start_color="FEF3C7", end_type="max", end_color="10B981"),
    )
    ws_matrix.views.sheetView[0].showGridLines = False
    auto_fit_columns(ws_matrix, min_width=16, max_width=24)

    # ------------------------------------------------------------------
    # 4. Top_Products Sheet (Formula-driven product ranking)
    # ------------------------------------------------------------------
    apply_title_banner(
        ws_prod,
        "Product Portfolio Performance Leaderboard",
        "All products ranked by total Profit with live SUMIFS calculations and profit margin bars",
        max_col=8,
    )
    p_headers = ["Rank", "Product Name", "Category", "Sub-Category", "Units Sold", "Revenue", "Profit", "Profit Margin %"]
    style_table_header(ws_prod, row=4, start_col=1, headers=p_headers)

    prod_meta = (
        df_out.groupby(["Product_Name", "Category", "Sub_Category"], as_index=False)["Profit"]
        .sum()
        .sort_values("Profit", ascending=False)
        .reset_index(drop=True)
    )
    for idx, prow in prod_meta.iterrows():
        r = 5 + idx
        fill = PatternFill("solid", fgColor=ZEBRA if idx % 2 == 1 else WHITE)
        ws_prod.cell(row=r, column=1, value=idx + 1).alignment = Alignment(horizontal="center")
        ws_prod.cell(row=r, column=2, value=prow["Product_Name"])
        ws_prod.cell(row=r, column=3, value=prow["Category"])
        ws_prod.cell(row=r, column=4, value=prow["Sub_Category"])
        c_u = ws_prod.cell(row=r, column=5, value=f'=SUMIFS({dref("Quantity")},{dref("Product_Name")},B{r})')
        c_rev = ws_prod.cell(row=r, column=6, value=f'=SUMIFS({dref("Revenue")},{dref("Product_Name")},B{r})')
        c_pf = ws_prod.cell(row=r, column=7, value=f'=SUMIFS({dref("Profit")},{dref("Product_Name")},B{r})')
        c_m = ws_prod.cell(row=r, column=8, value=f'=IF(F{r}>0,G{r}/F{r},0)')
        c_u.number_format = FMT_INT
        c_rev.number_format = FMT_CURRENCY
        c_pf.number_format = FMT_CURRENCY
        c_m.number_format = FMT_PCT
        for col_i in range(1, 9):
            cell = ws_prod.cell(row=r, column=col_i)
            cell.border = GRID_BORDER
            cell.fill = fill

    last_p_row = 4 + len(prod_meta)
    ws_prod.conditional_formatting.add(f"G5:G{last_p_row}", DataBarRule(start_type="min", end_type="max", color=TEAL))
    ws_prod.conditional_formatting.add(f"H5:H{last_p_row}", ColorScaleRule(start_type="min", start_color="FDE8E8", end_type="max", end_color="DCFCE7"))
    ws_prod.freeze_panes = "C5"
    ws_prod.views.sheetView[0].showGridLines = False
    auto_fit_columns(ws_prod, min_width=12, max_width=32)

    # ------------------------------------------------------------------
    # 5. Executive_Dashboard Sheet (KPI Cards + Tables + 3 Excel Charts)
    # ------------------------------------------------------------------
    ws_dash.views.sheetView[0].showGridLines = False
    apply_title_banner(
        ws_dash,
        "GLOBAL SALES & PROFITABILITY EXECUTIVE DASHBOARD",
        f"Period: {df_out['Order_Date'].min().strftime('%b %Y')} – {df_out['Order_Date'].max().strftime('%b %Y')}  |  Live Formulas Connected to Cleaned_Sales_Data ({len(df_out):,} Orders)",
        max_col=12,
    )
    ws_dash.row_dimensions[3].height = 12

    # KPI Cards (Row 4 = Label, Row 5 = Formula Value, Row 6 = Caption)
    kpis = [
        (1, 2, "TOTAL REVENUE", f'=SUM({dref("Revenue")})', FMT_CURRENCY, "USD Gross Net of Discount", NAVY),
        (3, 4, "TOTAL PROFIT", f'=SUM({dref("Profit")})', FMT_CURRENCY, "Net Operating Profit", TEAL),
        (5, 6, "PROFIT MARGIN", f'=IF(SUM({dref("Revenue")})>0,SUM({dref("Profit")})/SUM({dref("Revenue")}),0)', FMT_PCT, "Profit / Revenue Ratio", BLUE),
        (7, 8, "TOTAL ORDERS", f'=COUNTA({dref("Order_ID")})', FMT_INT, "Completed Transactions", AMBER),
        (9, 10, "AVG ORDER VALUE", f'=AVERAGE({dref("Revenue")})', FMT_CURRENCY_DEC, "Mean Revenue / Order", CORAL),
        (11, 12, "UNITS SOLD", f'=SUM({dref("Quantity")})', FMT_INT, "Total Item Quantity", "334155"),
    ]
    ws_dash.row_dimensions[4].height = 20
    ws_dash.row_dimensions[5].height = 32
    ws_dash.row_dimensions[6].height = 16
    for c1, c2, label, formula, num_fmt, caption, accent in kpis:
        ws_dash.merge_cells(start_row=4, start_column=c1, end_row=4, end_column=c2)
        ws_dash.merge_cells(start_row=5, start_column=c1, end_row=5, end_column=c2)
        ws_dash.merge_cells(start_row=6, start_column=c1, end_row=6, end_column=c2)

        top_c = ws_dash.cell(row=4, column=c1, value=label)
        top_c.font = Font(name="Calibri", size=9, bold=True, color=MUTED_TEXT)
        top_c.alignment = Alignment(horizontal="center", vertical="bottom")
        top_c.fill = PatternFill("solid", fgColor=ZEBRA)

        val_c = ws_dash.cell(row=5, column=c1, value=formula)
        val_c.font = Font(name="Calibri", size=17, bold=True, color=accent)
        val_c.number_format = num_fmt
        val_c.alignment = Alignment(horizontal="center", vertical="center")
        val_c.fill = PatternFill("solid", fgColor=ZEBRA)

        cap_c = ws_dash.cell(row=6, column=c1, value=caption)
        cap_c.font = Font(name="Calibri", size=8, italic=True, color="64748B")
        cap_c.alignment = Alignment(horizontal="center", vertical="top")
        cap_c.fill = PatternFill("solid", fgColor=ZEBRA)

        top_side = Side(style="thick", color=accent)
        for rr in (4, 5, 6):
            for cc in (c1, c2):
                ws_dash.cell(row=rr, column=cc).border = Border(
                    top=top_side if rr == 4 else None,
                    bottom=THIN_SIDE if rr == 6 else None,
                    left=THIN_SIDE if cc == c1 else None,
                    right=THIN_SIDE if cc == c2 else None,
                )

    ws_dash.row_dimensions[7].height = 14

    # Mini Summary Tables (Row 8+) feeding embedded Excel charts
    # Table A: Category Summary (Cols A-D)
    ws_dash.cell(row=8, column=1, value="Performance by Category").font = Font(size=11, bold=True, color=NAVY)
    style_table_header(ws_dash, row=9, start_col=1, headers=["Category", "Revenue", "Profit", "Margin %"], fill_color=NAVY)
    for i, cat in enumerate(categories):
        r = 10 + i
        ws_dash.cell(row=r, column=1, value=cat).border = GRID_BORDER
        ws_dash.cell(row=r, column=2, value=f'=SUMIFS({dref("Revenue")},{dref("Category")},A{r})').number_format = FMT_CURRENCY
        ws_dash.cell(row=r, column=3, value=f'=SUMIFS({dref("Profit")},{dref("Category")},A{r})').number_format = FMT_CURRENCY
        ws_dash.cell(row=r, column=4, value=f'=IF(B{r}>0,C{r}/B{r},0)').number_format = FMT_PCT
        for cc in range(2, 5):
            ws_dash.cell(row=r, column=cc).border = GRID_BORDER

    # Table B: Regional Summary (Cols F-I)
    ws_dash.cell(row=8, column=6, value="Performance by Region").font = Font(size=11, bold=True, color=NAVY)
    style_table_header(ws_dash, row=9, start_col=6, headers=["Region", "Revenue", "Profit", "Share %"], fill_color=TEAL)
    for i, reg in enumerate(regions):
        r = 10 + i
        ws_dash.cell(row=r, column=6, value=reg).border = GRID_BORDER
        ws_dash.cell(row=r, column=7, value=f'=SUMIFS({dref("Revenue")},{dref("Region")},F{r})').number_format = FMT_CURRENCY
        ws_dash.cell(row=r, column=8, value=f'=SUMIFS({dref("Profit")},{dref("Region")},F{r})').number_format = FMT_CURRENCY
        ws_dash.cell(row=r, column=9, value=f'=IF(SUM($G$10:$G$13)>0,G{r}/SUM($G$10:$G$13),0)').number_format = FMT_PCT
        for cc in range(7, 10):
            ws_dash.cell(row=r, column=cc).border = GRID_BORDER

    # Table C: Yearly Summary (Cols K-L -> compact YoY, wait let's put K-L for Year & Rev)
    years = sorted(df_out["Year"].unique())
    ws_dash.cell(row=8, column=11, value="Yearly Trend").font = Font(size=11, bold=True, color=NAVY)
    style_table_header(ws_dash, row=9, start_col=11, headers=["Year", "Revenue"], fill_color=BLUE)
    for i, yr in enumerate(years):
        r = 10 + i
        c_yr = ws_dash.cell(row=r, column=11, value=int(yr))
        c_yr.alignment = Alignment(horizontal="center")
        c_yr.border = GRID_BORDER
        c_rv = ws_dash.cell(row=r, column=12, value=f'=SUMIFS({dref("Revenue")},{dref("Year")},K{r})')
        c_rv.number_format = FMT_CURRENCY
        c_rv.border = GRID_BORDER

    # --- Embedded Excel Chart 1: Monthly Revenue & Profit Line Chart ---
    line_chart = LineChart()
    line_chart.title = "Monthly Revenue & Profit Trend (2024–2026)"
    line_chart.style = 10
    line_chart.y_axis.title = "USD"
    line_chart.y_axis.numFmt = "$#,##0"
    line_chart.height = 10.5
    line_chart.width = 24
    data_ref = Reference(ws_monthly, min_col=3, max_col=4, min_row=4, max_row=tot_m_row - 1)
    cats_ref = Reference(ws_monthly, min_col=1, min_row=5, max_row=tot_m_row - 1)
    line_chart.add_data(data_ref, titles_from_data=True)
    line_chart.set_categories(cats_ref)
    line_chart.series[0].graphicalProperties.line.solidFill = NAVY
    line_chart.series[0].graphicalProperties.line.width = 28000
    line_chart.series[1].graphicalProperties.line.solidFill = TEAL
    line_chart.series[1].graphicalProperties.line.width = 26000
    line_chart.legend.position = "t"
    ws_dash.add_chart(line_chart, "A16")

    # --- Embedded Excel Chart 2: Category Revenue vs Profit Bar Chart ---
    bar_chart = BarChart()
    bar_chart.type = "col"
    bar_chart.grouping = "clustered"
    bar_chart.title = "Revenue vs Profit by Category"
    bar_chart.y_axis.numFmt = "$#,##0"
    bar_chart.height = 9.5
    bar_chart.width = 13.5
    b_data = Reference(ws_dash, min_col=2, max_col=3, min_row=9, max_row=9 + len(categories))
    b_cats = Reference(ws_dash, min_col=1, min_row=10, max_row=9 + len(categories))
    bar_chart.add_data(b_data, titles_from_data=True)
    bar_chart.set_categories(b_cats)
    bar_chart.series[0].graphicalProperties.solidFill = NAVY
    bar_chart.series[1].graphicalProperties.solidFill = TEAL
    bar_chart.legend.position = "b"
    ws_dash.add_chart(bar_chart, "A34")

    # --- Embedded Excel Chart 3: Regional Revenue Share Pie Chart ---
    pie_chart = PieChart()
    pie_chart.title = "Revenue Share by Region"
    pie_chart.height = 9.5
    pie_chart.width = 11.5
    p_data = Reference(ws_dash, min_col=7, min_row=9, max_row=9 + len(regions))
    p_cats = Reference(ws_dash, min_col=6, min_row=10, max_row=9 + len(regions))
    pie_chart.add_data(p_data, titles_from_data=True)
    pie_chart.set_categories(p_cats)
    pie_chart.legend.position = "b"
    ws_dash.add_chart(pie_chart, "H34")

    # Set clean dashboard column widths
    dash_widths = {
        "A": 18, "B": 14, "C": 14, "D": 11, "E": 4,
        "F": 16, "G": 14, "H": 14, "I": 10, "J": 4,
        "K": 10, "L": 15,
    }
    for col_l, w in dash_widths.items():
        ws_dash.column_dimensions[col_l].width = w

    # ------------------------------------------------------------------
    # 6. Data_Dictionary Sheet
    # ------------------------------------------------------------------
    apply_title_banner(
        ws_dict,
        "Data Dictionary & Methodology",
        "Column definitions, cleaning transformations, and formulas used across this workbook",
        max_col=3,
    )
    style_table_header(ws_dict, row=4, start_col=1, headers=["Column / Field", "Data Type", "Description"])
    dict_rows = [
        ("Order_ID", "Text", "Unique transaction identifier (ORD-YYYY-NNNNN)"),
        ("Order_Date", "Date", "Date the customer placed the order"),
        ("Ship_Date", "Date", "Date the order was shipped"),
        ("Customer_ID", "Text", "Unique customer identifier (CUST-NNNN)"),
        ("Customer_Segment", "Text", "Consumer, Corporate, or Small Business"),
        ("Region / Country / City", "Text", "Geographic location of order (missing Regions imputed via Country)"),
        ("Category / Sub_Category", "Text", "Product hierarchy (standardized casing & trimmed whitespace)"),
        ("Product_Name", "Text", "SKU / product display name"),
        ("Sales_Rep", "Text", "Assigned account representative (missing imputed via Region mode)"),
        ("Channel", "Text", "Sales channel: Online, Retail Store, or Wholesale"),
        ("Quantity", "Integer", "Number of units sold per order line"),
        ("Unit_Price", "Currency", "Price per single unit before discount"),
        ("Discount", "Percent", "Fractional discount rate applied (0% to 35%)"),
        ("Gross_Sales", "Currency", "Unit_Price × Quantity prior to discount"),
        ("Discount_Amount", "Currency", "Gross_Sales − Revenue"),
        ("Revenue", "Currency", "Net sales value after discount"),
        ("Cost", "Currency", "Total product cost (COGS)"),
        ("Profit", "Currency", "Revenue − Cost (negative indicates loss-making order)"),
        ("Profit_Margin_Pct", "Percent", "(Profit / Revenue) × 100"),
        ("Payment_Method", "Text", "Credit Card, UPI / Digital Wallet, Bank Transfer, Net 30 Invoice"),
        ("Shipping_Mode / Days", "Text / Int", "Shipping tier and days elapsed between order and ship date"),
    ]
    for idx, (col_n, dtype, desc) in enumerate(dict_rows):
        r = 5 + idx
        fill = PatternFill("solid", fgColor=ZEBRA if idx % 2 == 1 else WHITE)
        for c_i, val in enumerate([col_n, dtype, desc], start=1):
            cell = ws_dict.cell(row=r, column=c_i, value=val)
            cell.border = GRID_BORDER
            cell.fill = fill
            if c_i == 1:
                cell.font = Font(bold=True, color=NAVY)
    ws_dict.views.sheetView[0].showGridLines = False
    ws_dict.column_dimensions["A"].width = 24
    ws_dict.column_dimensions["B"].width = 14
    ws_dict.column_dimensions["C"].width = 68

    OUT_XLSX.parent.mkdir(parents=True, exist_ok=True)
    wb.save(OUT_XLSX)
    print(f"Saved Excel dashboard workbook: {OUT_XLSX}")
    print(f"Sheets: {wb.sheetnames}")


if __name__ == "__main__":
    main()
