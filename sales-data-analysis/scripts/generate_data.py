"""
Generate a realistic multi-year retail & e-commerce sales dataset (2024-2026)
with intentional data quality issues so the Pandas cleaning pipeline can
demonstrate real-world preprocessing.
"""

from pathlib import Path
import numpy as np
import pandas as pd

SEED = 42
N_ORDERS = 5200
BASE_DIR = Path(__file__).resolve().parent.parent
RAW_PATH = BASE_DIR / "data" / "raw_sales_data.csv"


def main() -> None:
    rng = np.random.default_rng(SEED)
    RAW_PATH.parent.mkdir(parents=True, exist_ok=True)

    # Product catalog: Category -> Sub_Category -> list of (Product_Name, Base_Price, Cost_Ratio)
    catalog = {
        "Technology": {
            "Laptops": [
                ("ProBook 15 Ultra", 1199.0, 0.68),
                ("AirLite 14 Slim", 949.0, 0.66),
                ("WorkStation X17", 1649.0, 0.72),
            ],
            "Phones": [
                ("NovaPhone 15 Pro", 999.0, 0.65),
                ("PixelMax 9", 749.0, 0.63),
                ("BudgetTalk A5", 349.0, 0.60),
            ],
            "Accessories": [
                ("NoiseFree ANC Headphones", 249.0, 0.48),
                ("ErgoKey Mechanical Keyboard", 129.0, 0.42),
                ("UltraView 4K Webcam", 99.0, 0.45),
                ("PowerDock USB-C Hub", 79.0, 0.38),
            ],
        },
        "Office Furniture": {
            "Chairs": [
                ("AeroMesh Ergonomic Chair", 449.0, 0.56),
                ("ExecLeather High-Back Chair", 599.0, 0.58),
                ("FlexTask Stool", 189.0, 0.52),
            ],
            "Desks": [
                ("SmartLift Standing Desk", 679.0, 0.60),
                ("Compact Oak Home Desk", 329.0, 0.55),
                ("Corner Pro L-Desk", 549.0, 0.59),
            ],
            "Storage": [
                ("SteelFile 3-Drawer Cabinet", 219.0, 0.54),
                ("Modular Bookshelf 5-Tier", 169.0, 0.51),
            ],
        },
        "Office Supplies": {
            "Paper & Stationery": [
                ("Premium Copy Paper (5-Ream)", 39.0, 0.45),
                ("Executive Notebook Pack", 24.0, 0.35),
                ("Archival Binder Set", 29.0, 0.40),
            ],
            "Art & Presentation": [
                ("Glass Whiteboard 4x3ft", 149.0, 0.50),
                ("ProMarker Studio Set (48pc)", 45.0, 0.38),
            ],
            "Labels & Shipping": [
                ("Thermal Label Roll Pack", 34.0, 0.36),
                ("HeavyDuty Packing Tape (12pk)", 28.0, 0.34),
            ],
        },
        "Smart Home": {
            "Lighting": [
                ("LumiSmart LED Strip Kit", 69.0, 0.44),
                ("Circadian Desk Lamp", 89.0, 0.46),
            ],
            "Security": [
                ("GuardCam 2K Indoor", 119.0, 0.52),
                ("SafeDoor Video Bell", 179.0, 0.55),
            ],
            "Climate": [
                ("EcoTherm Smart Thermostat", 199.0, 0.53),
                ("PureAir HEPA Mini", 159.0, 0.50),
            ],
        },
    }

    products = []
    for cat, subs in catalog.items():
        for sub, items in subs.items():
            for name, price, cost_ratio in items:
                products.append((cat, sub, name, price, cost_ratio))
    # Weighted so Office Supplies/Accessories sell more units frequently
    prod_weights = np.array([
        0.04, 0.045, 0.025,   # Laptops
        0.05, 0.05, 0.045,    # Phones
        0.06, 0.055, 0.05, 0.055,  # Accessories
        0.035, 0.025, 0.03,   # Chairs
        0.028, 0.035, 0.022,  # Desks
        0.025, 0.03,          # Storage
        0.06, 0.05, 0.04,     # Paper
        0.025, 0.03,          # Art
        0.035, 0.035,         # Labels
        0.025, 0.02,          # Lighting
        0.022, 0.018,         # Security
        0.018, 0.017,         # Climate
    ])
    prod_weights = prod_weights / prod_weights.sum()

    # Regions, Cities & Regional demand weights
    geo_map = {
        "North America": [("New York", "USA"), ("San Francisco", "USA"), ("Chicago", "USA"), ("Toronto", "Canada")],
        "Europe": [("London", "UK"), ("Berlin", "Germany"), ("Paris", "France"), ("Amsterdam", "Netherlands")],
        "Asia-Pacific": [("Bengaluru", "India"), ("Singapore", "Singapore"), ("Tokyo", "Japan"), ("Sydney", "Australia")],
        "Latin America": [("Sao Paulo", "Brazil"), ("Mexico City", "Mexico"), ("Bogota", "Colombia")],
    }
    regions = list(geo_map.keys())
    region_weights = [0.38, 0.28, 0.24, 0.10]

    # Sales reps mapped per region
    reps_by_region = {
        "North America": ["Aarav Mehta", "Elena Brooks", "Marcus Reed"],
        "Europe": ["Sophie Laurent", "Lukas Weber", "Hannah Patel"],
        "Asia-Pacific": ["Priya Nair", "Kenji Sato", "Liam Carter"],
        "Latin America": ["Mateo Silva", "Camila Reyes"],
    }

    segments = ["Consumer", "Corporate", "Small Business"]
    segment_weights = [0.46, 0.30, 0.24]

    channels = ["Online", "Retail Store", "Wholesale"]
    channel_weights = [0.54, 0.28, 0.18]

    payment_methods = ["Credit Card", "UPI / Digital Wallet", "Bank Transfer", "Net 30 Invoice"]
    shipping_modes = ["Standard", "Express", "Same Day", "Economy"]
    shipping_weights = [0.48, 0.27, 0.08, 0.17]

    # Customer pool (650 recurring customers for RFM / repeat analysis)
    n_customers = 650
    cust_ids = [f"CUST-{i:04d}" for i in range(1, n_customers + 1)]
    cust_segments = rng.choice(segments, size=n_customers, p=segment_weights)
    cust_regions = rng.choice(regions, size=n_customers, p=region_weights)
    # Power-law like customer activity weights
    cust_activity = rng.pareto(1.8, size=n_customers) + 0.5
    cust_activity /= cust_activity.sum()

    # Date range: 2024-01-01 to 2026-12-28 with realistic growth + Q4 seasonality
    all_dates = pd.date_range("2024-01-01", "2026-12-28", freq="D")
    year_growth = {2024: 1.00, 2025: 1.18, 2026: 1.38}
    month_seasonality = {
        1: 0.78, 2: 0.80, 3: 0.92, 4: 0.88, 5: 0.95, 6: 0.98,
        7: 0.90, 8: 0.96, 9: 1.05, 10: 1.12, 11: 1.34, 12: 1.42,
    }
    date_weights = np.array([
        year_growth[d.year] * month_seasonality[d.month] * (1.10 if d.dayofweek in (4, 5) else 0.96)
        for d in all_dates
    ])
    date_weights /= date_weights.sum()

    order_dates = pd.to_datetime(rng.choice(all_dates, size=N_ORDERS, p=date_weights))
    order_dates = np.sort(order_dates)

    rows = []
    for idx in range(N_ORDERS):
        odate = pd.Timestamp(order_dates[idx])
        c_idx = int(rng.choice(n_customers, p=cust_activity))
        cid = cust_ids[c_idx]
        segment = cust_segments[c_idx]
        region = cust_regions[c_idx]
        city, country = geo_map[region][int(rng.integers(0, len(geo_map[region])))]
        rep = rng.choice(reps_by_region[region])

        p_idx = int(rng.choice(len(products), p=prod_weights))
        category, sub_cat, prod_name, base_price, cost_ratio = products[p_idx]

        channel = rng.choice(channels, p=channel_weights)
        if segment == "Corporate" and channel == "Retail Store" and rng.random() < 0.45:
            channel = "Wholesale"

        ship_mode = rng.choice(shipping_modes, p=shipping_weights)
        ship_delay = {
            "Same Day": int(rng.integers(0, 2)),
            "Express": int(rng.integers(1, 3)),
            "Standard": int(rng.integers(3, 7)),
            "Economy": int(rng.integers(6, 11)),
        }[ship_mode]
        sdate = odate + pd.Timedelta(days=ship_delay)

        # Payment method influenced by segment/channel
        if channel == "Wholesale":
            pay_method = rng.choice(["Net 30 Invoice", "Bank Transfer", "Credit Card"], p=[0.50, 0.35, 0.15])
        else:
            pay_method = rng.choice(payment_methods[:3], p=[0.52, 0.36, 0.12])

        # Quantity depends on channel & category
        if channel == "Wholesale":
            qty = int(rng.integers(3, 18))
        elif category == "Office Supplies":
            qty = int(rng.integers(1, 10))
        else:
            qty = int(rng.integers(1, 5))

        # Slight realistic price variation (+/- 4%)
        unit_price = round(base_price * rng.uniform(0.96, 1.04), 2)

        # Discount logic: higher in Q4, wholesale, and occasionally excessive (creating loss-makers!)
        disc_pool = [0.0, 0.05, 0.10, 0.15, 0.20, 0.25, 0.35]
        if channel == "Wholesale":
            disc_probs = [0.05, 0.15, 0.25, 0.25, 0.18, 0.08, 0.04]
        elif odate.month in (11, 12):
            disc_probs = [0.10, 0.15, 0.22, 0.20, 0.18, 0.10, 0.05]
        else:
            disc_probs = [0.42, 0.20, 0.16, 0.10, 0.06, 0.04, 0.02]
        discount = float(rng.choice(disc_pool, p=disc_probs))

        gross = unit_price * qty
        revenue = round(gross * (1.0 - discount), 2)
        unit_cost = base_price * cost_ratio * rng.uniform(0.95, 1.05)
        cost = round(unit_cost * qty, 2)
        profit = round(revenue - cost, 2)

        rows.append({
            "Order_ID": f"ORD-{odate.year}-{idx + 10001:05d}",
            "Order_Date": odate.strftime("%Y-%m-%d"),
            "Ship_Date": sdate.strftime("%Y-%m-%d"),
            "Customer_ID": cid,
            "Customer_Segment": segment,
            "Region": region,
            "Country": country,
            "City": city,
            "Category": category,
            "Sub_Category": sub_cat,
            "Product_Name": prod_name,
            "Sales_Rep": rep,
            "Channel": channel,
            "Quantity": qty,
            "Unit_Price": unit_price,
            "Discount": discount,
            "Revenue": revenue,
            "Cost": cost,
            "Profit": profit,
            "Payment_Method": pay_method,
            "Shipping_Mode": ship_mode,
        })

    df = pd.DataFrame(rows)

    # Inject realistic data quality issues for cleaning demonstration
    # 1. Missing values in Region, Sales_Rep, Discount, and Payment_Method
    miss_region = rng.choice(df.index, size=18, replace=False)
    miss_rep = rng.choice(df.index, size=12, replace=False)
    miss_disc = rng.choice(df.index, size=22, replace=False)
    miss_pay = rng.choice(df.index, size=15, replace=False)
    df.loc[miss_region, "Region"] = np.nan
    df.loc[miss_rep, "Sales_Rep"] = np.nan
    df.loc[miss_disc, "Discount"] = np.nan
    df.loc[miss_pay, "Payment_Method"] = np.nan

    # 2. Inconsistent whitespace & casing
    messy_cat = rng.choice(df.index, size=30, replace=False)
    df.loc[messy_cat[:15], "Category"] = df.loc[messy_cat[:15], "Category"].str.lower()
    df.loc[messy_cat[15:], "Category"] = "  " + df.loc[messy_cat[15:], "Category"] + " "
    messy_city = rng.choice(df.index, size=20, replace=False)
    df.loc[messy_city, "City"] = " " + df.loc[messy_city, "City"].str.upper() + "  "

    # 3. Duplicate rows (35 duplicates)
    dup_rows = df.sample(n=35, random_state=SEED)
    df = pd.concat([df, dup_rows], ignore_index=True)

    # 4. Shuffle rows slightly so dedup & sorting actually matters
    df = df.sample(frac=1.0, random_state=SEED).reset_index(drop=True)

    df.to_csv(RAW_PATH, index=False)
    print(f"Generated raw sales dataset: {RAW_PATH}")
    print(f"Rows: {len(df):,} (includes 35 injected duplicates & 67 missing cells) | Columns: {df.shape[1]}")


if __name__ == "__main__":
    main()
