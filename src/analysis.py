"""
Exploratory analysis of the cleaned AdventureWorks data (pandas + numpy + matplotlib).

Produces
--------
* reports/kpi_summary.csv        - headline KPIs (same ideas as the Power BI cards)
* reports/*.csv                  - grouped summaries (category, country, channel, year ...)
* images/*.png                   - charts used in the README
"""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from src.etl_pipeline import PROCESSED_DIR, ROOT

REPORTS = ROOT / "reports"
IMAGES = ROOT / "images"
plt.rcParams.update({"figure.dpi": 120, "axes.spines.top": False, "axes.spines.right": False})
BLUE = "#1f4e79"


def load_master() -> pd.DataFrame:
    return pd.read_csv(PROCESSED_DIR / "master_sales.csv", parse_dates=["orderdate", "duedate", "shipdate"], low_memory=False)


def kpis(df: pd.DataFrame) -> pd.DataFrame:
    total_sales = df["sales_amount"].sum()
    total_profit = df["profit"].sum()
    out = {
        "Total Sales": total_sales,
        "Total Cost": df["total_product_cost"].sum(),
        "Total Profit": total_profit,
        "Profit Margin %": total_profit / total_sales * 100,
        "Total Orders": df["sales_order"].nunique(),
        "Total Order Lines": len(df),
        "Total Quantity Sold": df["order_quantity"].sum(),
        "Unique Customers": df.loc[df["customerkey"] != -1, "customerkey"].nunique(),
        "Unique Resellers": df.loc[df["resellerkey"] != -1, "resellerkey"].nunique(),
        "Avg Order Value": df.groupby("sales_order")["sales_amount"].sum().mean(),
        "Median Order Line Value": np.median(df["sales_amount"]),
        "Avg Days To Ship": df["days_to_ship"].mean(),
        "Loss-making Lines": int(df["is_loss_making"].sum()),
    }
    return pd.Series(out, name="value").round(2).to_frame()


def summarize(df: pd.DataFrame, by, name: str) -> pd.DataFrame:
    g = (
        df.groupby(by, observed=True)
        .agg(sales=("sales_amount", "sum"), profit=("profit", "sum"),
             quantity=("order_quantity", "sum"), orders=("sales_order", "nunique"))
        .assign(margin_pct=lambda x: np.round(x["profit"] / x["sales"] * 100, 2))
        .sort_values("sales", ascending=False)
        .round(2)
    )
    g.to_csv(REPORTS / f"{name}.csv")
    return g


def outlier_report(df: pd.DataFrame) -> dict:
    """IQR-based outlier detection on order-line value using numpy percentiles."""
    q1, q3 = np.percentile(df["sales_amount"], [25, 75])
    upper = q3 + 1.5 * (q3 - q1)
    return {"q1": round(q1, 2), "q3": round(q3, 2), "upper_fence": round(upper, 2),
            "outlier_lines": int((df["sales_amount"] > upper).sum())}


def _bar(series: pd.Series, title: str, fname: str, horizontal=True):
    fig, ax = plt.subplots(figsize=(8, 4.5))
    if horizontal:
        series.sort_values().plot.barh(ax=ax, color=BLUE)
        ax.xaxis.set_major_formatter(plt.FuncFormatter(lambda x, _: f"${x/1e6:,.1f}M"))
    else:
        series.plot.bar(ax=ax, color=BLUE, rot=0)
        ax.yaxis.set_major_formatter(plt.FuncFormatter(lambda y, _: f"${y/1e6:,.1f}M"))
    ax.set_title(title, fontweight="bold")
    ax.set_ylabel("")
    ax.set_xlabel("")
    fig.tight_layout()
    fig.savefig(IMAGES / fname)
    plt.close(fig)


def charts(df: pd.DataFrame, by_cat: pd.DataFrame, by_country: pd.DataFrame, by_fy: pd.DataFrame) -> None:
    _bar(by_cat["sales"], "Sales by Product Category", "sales_by_category.png")
    _bar(by_country["sales"], "Sales by Country", "sales_by_country.png")

    fig, ax = plt.subplots(figsize=(8, 4.5))
    x = np.arange(len(by_fy))
    w = 0.38
    ax.bar(x - w/2, by_fy["sales"], w, label="Sales", color=BLUE)
    ax.bar(x + w/2, by_fy["profit"], w, label="Profit", color="#f28e2b")
    ax.set_xticks(x, by_fy.index)
    ax.yaxis.set_major_formatter(plt.FuncFormatter(lambda y, _: f"${y/1e6:,.0f}M"))
    ax.set_title("Sales vs Profit by Fiscal Year", fontweight="bold")
    ax.legend(frameon=False)
    fig.tight_layout()
    fig.savefig(IMAGES / "sales_vs_profit_fy.png")
    plt.close(fig)

    monthly = df.set_index("orderdate")["sales_amount"].resample("MS").sum()
    fig, ax = plt.subplots(figsize=(9, 4.5))
    ax.plot(monthly.index, monthly.values, color=BLUE, lw=2, label="Monthly sales")
    ax.plot(monthly.index, monthly.rolling(3).mean(), color="#e15759", lw=2, ls="--", label="3-month moving avg")
    ax.yaxis.set_major_formatter(plt.FuncFormatter(lambda y, _: f"${y/1e6:,.1f}M"))
    ax.set_title("Monthly Sales Trend", fontweight="bold")
    ax.legend(frameon=False)
    fig.tight_layout()
    fig.savefig(IMAGES / "monthly_sales_trend.png")
    plt.close(fig)


def run() -> None:
    REPORTS.mkdir(exist_ok=True)
    IMAGES.mkdir(exist_ok=True)
    df = load_master()

    k = kpis(df)
    k.to_csv(REPORTS / "kpi_summary.csv")
    by_cat = summarize(df, "category", "sales_by_category")
    by_sub = summarize(df, ["category", "subcategory"], "sales_by_subcategory")
    by_country = summarize(df, "territory_country", "sales_by_country")
    by_region = summarize(df, "territory_region", "sales_by_region")
    by_channel = summarize(df, "channel", "sales_by_channel")
    by_fy = summarize(df, "fiscal_year", "sales_by_fiscal_year").sort_index()
    top_products = summarize(df, "product", "sales_by_product").head(5)
    summarize(df, "business_type", "sales_by_business_type")

    # year-over-year growth with pandas + numpy
    yoy = by_fy["sales"].pct_change().mul(100).round(2)
    yoy.to_csv(REPORTS / "yoy_growth.csv", header=["yoy_sales_growth_pct"])

    # correlation matrix of numeric drivers
    corr = df[["order_quantity", "unit_price", "sales_amount", "total_product_cost", "profit"]].corr().round(3)
    corr.to_csv(REPORTS / "correlation_matrix.csv")

    out = outlier_report(df)
    charts(df, by_cat, by_country, by_fy)

    print("=== KPIs ===");               print(k.to_string())
    print("\n=== By category ===");      print(by_cat.to_string())
    print("\n=== By country ===");       print(by_country.to_string())
    print("\n=== By channel ===");       print(by_channel.to_string())
    print("\n=== By fiscal year ===");   print(by_fy.to_string())
    print("\n=== YoY growth % ===");     print(yoy.to_string())
    print("\n=== Top 5 products ===");   print(top_products[['sales','profit']].to_string())
    print("\n=== Outliers (IQR) ===");   print(out)
    print("\n=== Correlation ===");      print(corr.to_string())


if __name__ == "__main__":
    run()
