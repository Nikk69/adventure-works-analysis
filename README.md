# 🚴 AdventureWorks Sales Analysis — Python (pandas, NumPy) + Power BI

An end-to-end data analysis project on the **AdventureWorks Sales** dataset (bikes, components, clothing and accessories sold through Internet and Reseller channels across 6 countries).

The project has two parts that work together:

1. **Power BI dashboard** – data cleaning, transformation, modelling and an 8-page interactive dashboard.
2. **Python pipeline (pandas + NumPy)** – a reproducible ETL and analysis script that cleans the same data, engineers features, calculates KPIs and generates reports and charts.

---

## 📌 Project Objective

Help a bicycle company understand **what sells, where it sells, to whom, and how profitable it is**, by answering questions such as:

- How are sales and profit changing over fiscal years and months?
- Which product categories, subcategories and products drive revenue and profit?
- Which countries / regions perform best?
- How do Internet and Reseller channels compare in profitability?
- Who are the customers and resellers behind the sales?

---

## 🗂️ Dataset

Source file: `data/raw/AdventureWorks_Sales.xlsx` (one Excel workbook, 7 sheets, star-schema style).

| Sheet | Type | Rows | Description |
|---|---|---|---|
| `Sales_data` | Fact | 121,253 | Order lines: quantity, unit price, cost, sales amount, date keys |
| `Sales Order_data` | Dimension | 121,253 | Sales order number and channel (Internet / Reseller) |
| `Product_data` | Dimension | 397 | Product, colour, model, subcategory, category, list price |
| `Customer_data` | Dimension | 18,485 | Customer name and location |
| `Reseller_data` | Dimension | 702 | Reseller name, business type, location |
| `Sales Territory_data` | Dimension | 11 | Region, country, group |
| `Date_data` | Dimension | 1,461 | Calendar and fiscal year / quarter / month |

**Period covered:** July 2017 – June 2020 (FY2018 – FY2020).

---

## 🛠️ Tools & Technologies

| Area | Tools |
|---|---|
| Data cleaning & transformation | **Power BI (Power Query)**, **Python – pandas** |
| Numerical computing | **Python – NumPy** |
| Visualisation | **Power BI** (dashboard), **matplotlib** (Python charts) |
| Data modelling & measures | **Power BI – DAX**, star schema |
| Source data | Excel (`.xlsx`) |
| Version control | Git & GitHub |

### How pandas and NumPy are used

| Library | Used for |
|---|---|
| `pandas` | Reading all Excel sheets, type conversion, null handling, de-duplication, `merge()` of fact + dimension tables with `validate=` checks, `groupby().agg()` summaries, resampling for monthly trends, `pct_change()` for YoY growth, `corr()` |
| `numpy` | `np.where` flags (loss-making lines), safe division for profit margin (`np.divide`), `np.percentile` for IQR outlier detection, `np.median`, binning with `np.inf`, array maths for charts |

---

## 🔄 Workflow

```
AdventureWorks_Sales.xlsx
        │
        ├──► Power BI: clean → transform → model → DAX measures → 8-page dashboard
        │
        └──► Python:  Extract → Clean → Transform → Merge → Validate → Load → Analyse
                         │                                              │
                         ▼                                              ▼
                data/processed/*.csv                       reports/*.csv + images/*.png
```

### Data cleaning & transformation performed (Python)

- Loaded all 7 sheets and standardised column names to `snake_case`
- Stripped whitespace in text columns and dropped duplicate rows
- Converted integer date keys (e.g. `20170702`) into real `datetime` columns
- Handled missing values:
  - `ship date` – 2,113 blank values kept as null and flagged with `is_shipped` (order not shipped yet)
  - `color` – 56 missing product colours filled with `"Not Specified"`
- Replaced the `[Not Applicable]` placeholder rows (key `-1`) in Customer / Reseller with proper nulls (Internet sales have no reseller; Reseller sales have no customer)
- Engineered new columns: `profit`, `profit_margin_pct`, `days_to_ship`, `days_to_due`, `order_year`, `order_month`, `order_quarter`, `order_weekday`, `is_loss_making`, `order_size_band`
- Merged the star schema into a single analysis table (`master_sales.csv`, 121,253 rows × 49 columns)
- Added data-quality assertions (row count preserved, unique order lines, no missing category / territory, positive sales)

---

## 📊 Power BI Dashboard

File: `dashboard/Adventure_Works_Dashboard.pbix` (open with Power BI Desktop).

| Page | What it shows |
|---|---|
| **Executive Overview** | KPI cards, sales trend, sales by category, total sales vs profit by fiscal year |
| **Product Analytics** | Sales and profit by colour, top 5 products by sales, product table |
| **Customer Analytics** | Customers by category, by country and by fiscal year, customer table |
| **Territory Analytics** | Sales by country (map), sales by country, sales and profit by region |
| **Reseller Analytics** | Sales by business type, resellers by country, business type mix |
| **Profitability Analytics** | Profit by month, profit by category, profit KPIs |

Every page has slicers (filters) so users can drill down by year, category, country and more.

### Dashboard Preview

**Executive Overview**
![Executive Overview](images/dashboard-executive-overview-page.png)

**Product Analytics**
![Product Analytics](images/dashboard-product-analytics-page.png)

**Customer Analytics**
![Customer Analytics](images/dashboard-customer-analytics-page.png)

**Territory Analytics**
![Territory Analytics](images/dashboard-territory-analytics-page.png)

**Reseller Analytics**
![Reseller Analytics](images/dashboard-reseller-analytics-page.png)

**Profitability Analytics**
![Profitability Analytics](images/dashboard-profitability-analytics-page.png)

---

## 📈 Key Findings (from the Python analysis)

| KPI | Value |
|---|---|
| Total Sales | **$109.8M** |
| Total Profit | **$12.55M** |
| Profit Margin | **11.4%** |
| Total Orders | 31,455 |
| Quantity Sold | 274,776 |
| Unique Customers / Resellers | 18,484 / 635 |
| Average days to ship | 7 |

- **Growth:** sales grew from $23.9M (FY2018) to $34.1M (FY2019, +42.8%) and $51.9M (FY2020, +52.3%).
- **Bikes dominate revenue** – $94.6M of sales (about 86%) – but **Accessories have the best margin (~49.9%)** versus 11.1% for Bikes.
- **United States is the largest market** ($63.0M), while **Australia has the strongest margin among countries (33.6%)**.
- **Channel contrast:** Reseller sales bring more revenue ($80.5M) but almost no profit (0.6% margin); Internet sales bring $29.4M with a **41.2% margin**.
- **Top products** are all from the *Mountain-200* bike range.
- About 21.8K order lines (18%) are loss-making, mostly on the reseller side – worth a pricing review.

### Charts

| | |
|---|---|
| ![Sales by Category](images/sales_by_category.png) | ![Sales by Country](images/sales_by_country.png) |
| ![Sales vs Profit by FY](images/sales_vs_profit_fy.png) | ![Monthly Sales Trend](images/monthly_sales_trend.png) |

> Note: June 2020 contains data only until 15 June, so the last point of the monthly trend is a partial month.

---

## 📁 Project Structure

```
adventure-works-analysis/
├── data/
│   ├── raw/AdventureWorks_Sales.xlsx      # original dataset
│   └── processed/                          # cleaned CSVs (generated)
├── dashboard/
│   └── Adventure_Works_Dashboard.pbix      # Power BI report
├── src/
│   ├── etl_pipeline.py                     # extract, clean, transform, merge, validate, load
│   └── analysis.py                         # KPIs, summaries, outliers, charts
├── reports/                                # KPI and summary CSVs (generated)
├── images/                                 # charts used in this README (generated)
├── main.py                                 # runs the full pipeline
├── requirements.txt
├── .gitignore
└── README.md
```

---

## ▶️ How to Run

```bash
# 1. Clone the repository
git clone https://github.com/Nikk69/adventure-works-analysis.git
cd adventure-works-analysis

# 2. (Optional) create a virtual environment
python -m venv venv
venv\Scripts\activate        # Windows
# source venv/bin/activate   # macOS / Linux

# 3. Install dependencies
pip install -r requirements.txt

# 4. Run the whole pipeline
python main.py
```

This creates the cleaned CSV files in `data/processed/`, summary tables in `reports/` and charts in `images/`.

To view the dashboard, open `dashboard/Adventure_Works_Dashboard.pbix` in **Power BI Desktop**.

---

## 🚀 Future Improvements

- Load the cleaned data into a SQL database / AWS S3 and connect Power BI to it
- Add a Jupyter notebook with step-by-step EDA
- Add customer segmentation (RFM analysis) and sales forecasting
- Automate the pipeline with a scheduler

---

## 👤 Author

**Nikhil Raj** – B.Tech ECE, BIT Mesra  
· [GitHub](https://github.com/Nikk69)
