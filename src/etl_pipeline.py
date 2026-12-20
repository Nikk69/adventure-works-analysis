"""
ETL pipeline for the AdventureWorks Sales dataset (pandas + numpy).

Steps
-----
1. Extract  : read every sheet of the raw Excel workbook
2. Clean    : fix types, handle nulls / placeholder keys, strip text, drop duplicates
3. Transform: build date fields, profit, margin and other engineered columns
4. Model    : merge the star schema (fact + dimensions) into one analysis table
5. Load     : save cleaned tables and the merged table as CSV files
"""
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RAW_FILE = ROOT / "data" / "raw" / "AdventureWorks_Sales.xlsx"
PROCESSED_DIR = ROOT / "data" / "processed"


# --------------------------------------------------------------------------- #
# 1. Extract
# --------------------------------------------------------------------------- #
def extract(path: Path = RAW_FILE) -> dict[str, pd.DataFrame]:
    """Read all sheets into a dict of DataFrames, e.g. tables['Sales_data']."""
    return pd.read_excel(path, sheet_name=None)


# --------------------------------------------------------------------------- #
# 2. Clean
# --------------------------------------------------------------------------- #
def _strip_text(df: pd.DataFrame) -> pd.DataFrame:
    """Trim leading/trailing whitespace in every text column."""
    for col in df.select_dtypes(include=["object", "string"]).columns:
        df[col] = df[col].astype("string").str.strip()
    return df


def _datekey_to_datetime(series: pd.Series) -> pd.Series:
    """Convert integer keys like 20170702 into proper datetimes (NaT if missing)."""
    return pd.to_datetime(series.astype("Int64").astype("string"), format="%Y%m%d", errors="coerce")


def clean_tables(tables: dict[str, pd.DataFrame]) -> dict[str, pd.DataFrame]:
    """Clean each table and return a new dict with tidy names."""
    t = {name.replace("_data", ""): df.copy() for name, df in tables.items()}
    t = {name: _strip_text(df).drop_duplicates() for name, df in t.items()}

    # Column names -> snake_case for easy use in Python
    for name, df in t.items():
        df.columns = (
            df.columns.str.strip()
            .str.lower()
            .str.replace(r"[^a-z0-9]+", "_", regex=True)
            .str.strip("_")
        )

    # --- Sales (fact table) ---------------------------------------------------
    sales = t["Sales"]
    for col in ["orderdatekey", "duedatekey", "shipdatekey"]:
        sales[col.replace("key", "")] = _datekey_to_datetime(sales[col])
    sales["is_shipped"] = sales["shipdatekey"].notna()          # null ship date = not shipped yet
    sales["days_to_ship"] = (sales["shipdate"] - sales["orderdate"]).dt.days
    sales["days_to_due"] = (sales["duedate"] - sales["orderdate"]).dt.days
    t["Sales"] = sales

    # --- Product ---------------------------------------------------------------
    product = t["Product"]
    product["color"] = product["color"].fillna("Not Specified")  # missing colour on non-coloured items
    t["Product"] = product

    # --- Customer / Reseller: -1 key is the "[Not Applicable]" placeholder row ---
    # (an internet sale has no reseller, a reseller sale has no customer)
    for name in ["Customer", "Reseller"]:
        df = t[name]
        df.replace("[Not Applicable]", pd.NA, inplace=True)
        t[name] = df

    # --- Date dimension ---------------------------------------------------------
    t["Date"]["date"] = pd.to_datetime(t["Date"]["date"])
    return t


# --------------------------------------------------------------------------- #
# 3. Transform (feature engineering with pandas + numpy)
# --------------------------------------------------------------------------- #
def add_metrics(sales: pd.DataFrame) -> pd.DataFrame:
    """Add profit, margin and time-based features."""
    s = sales.copy()
    s["profit"] = s["sales_amount"] - s["total_product_cost"]
    # np.where + np.divide avoids divide-by-zero warnings
    s["profit_margin_pct"] = np.round(
        np.divide(s["profit"], s["sales_amount"], out=np.zeros(len(s)), where=s["sales_amount"] != 0) * 100, 2
    )
    s["order_year"] = s["orderdate"].dt.year
    s["order_month"] = s["orderdate"].dt.month
    s["order_quarter"] = s["orderdate"].dt.quarter
    s["order_month_name"] = s["orderdate"].dt.strftime("%b")
    s["order_weekday"] = s["orderdate"].dt.day_name()
    s["is_loss_making"] = np.where(s["profit"] < 0, 1, 0)
    s["order_size_band"] = pd.cut(
        s["order_quantity"], bins=[0, 1, 3, 10, np.inf], labels=["1", "2-3", "4-10", "10+"]
    )
    return s


# --------------------------------------------------------------------------- #
# 4. Model: merge star schema into one flat table
# --------------------------------------------------------------------------- #
def build_master_table(t: dict[str, pd.DataFrame]) -> pd.DataFrame:
    sales = add_metrics(t["Sales"])

    order = t["Sales Order"][["salesorderlinekey", "channel", "sales_order"]]
    product = t["Product"][["productkey", "product", "color", "model", "subcategory", "category", "list_price"]]
    territory = t["Sales Territory"].rename(columns={"region": "territory_region", "country": "territory_country", "group": "territory_group"})
    date = t["Date"][["datekey", "fiscal_year", "fiscal_quarter", "monthkey"]].rename(columns={"datekey": "orderdatekey"})
    customer = t["Customer"][["customerkey", "customer", "country_region"]].rename(columns={"country_region": "customer_country"})
    reseller = t["Reseller"][["resellerkey", "reseller", "business_type", "country_region"]].rename(columns={"country_region": "reseller_country"})

    df = (
        sales.merge(order, on="salesorderlinekey", how="left", validate="1:1")
        .merge(product, on="productkey", how="left", validate="m:1")
        .merge(territory, on="salesterritorykey", how="left", validate="m:1")
        .merge(date, on="orderdatekey", how="left", validate="m:1")
        .merge(customer, on="customerkey", how="left", validate="m:1")
        .merge(reseller, on="resellerkey", how="left", validate="m:1")
    )
    return df


# --------------------------------------------------------------------------- #
# 5. Validate + Load
# --------------------------------------------------------------------------- #
def validate(df: pd.DataFrame, raw_rows: int) -> None:
    """Basic data-quality checks. Raises AssertionError if something is off."""
    assert len(df) == raw_rows, "Row count changed during merges"
    assert df["salesorderlinekey"].is_unique, "Duplicate order lines found"
    assert df["category"].notna().all(), "Sales rows without product category"
    assert df["territory_region"].notna().all(), "Sales rows without territory"
    assert (df["sales_amount"] > 0).all(), "Non-positive sales amount found"


def load(t: dict[str, pd.DataFrame], master: pd.DataFrame, out_dir: Path = PROCESSED_DIR) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)
    for name, df in t.items():
        df.to_csv(out_dir / f"clean_{name.lower().replace(' ', '_')}.csv", index=False)
    master.to_csv(out_dir / "master_sales.csv", index=False)


def run() -> pd.DataFrame:
    raw = extract()
    raw_rows = len(raw["Sales_data"])
    tables = clean_tables(raw)
    master = build_master_table(tables)
    validate(master, raw_rows)
    load(tables, master)
    print(f"ETL complete -> {len(master):,} rows x {master.shape[1]} columns saved to {PROCESSED_DIR}")
    return master


if __name__ == "__main__":
    run()
