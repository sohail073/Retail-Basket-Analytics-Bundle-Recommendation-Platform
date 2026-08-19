# BasketWise — Retail Basket Analytics & Bundle Recommendation Platform

BasketWise is a Python and Streamlit application that turns retail transaction data into product actions, bundle recommendations, and hidden revenue opportunities. It accepts a demo dataset or a user-uploaded CSV/Excel file and presents decision-ready results in an interactive dashboard.

## Why this project

Retail teams often have transaction data but lack a simple way to identify which products drive baskets, which pairs should be promoted together, and where stock or promotion decisions need attention. BasketWise addresses that gap with a reproducible analytics pipeline and an interactive dashboard.

## Features

- Upload CSV, XLSX, or XLS retail transaction data, or explore the included demo dataset.
- Validate required columns, data types, basic quality issues, and small basket sizes.
- Segment products by revenue and transaction frequency.
- Classify demand and price behavior using monthly sales and price variation.
- Calculate recommended stock levels, reorder points, and basket penetration.
- Discover product pairs with FP-Growth association rules and rank them by support, lift, attach rate, and estimated incremental revenue.
- Explore product actions, bundle recommendations, and hidden opportunities in Streamlit.

## Architecture

```text
CSV/XLSX upload or demo data
            |
            v
Validation and data cleaning
            |
            v
Product analytics ----> Bundle analytics (FP-Growth)
            |                       |
            +----------+------------+
                       v
        Product and bundle action tables
                       |
                       v
             Streamlit dashboard
```

## Tech stack

- Python
- Pandas
- Streamlit
- Plotly
- mlxtend / FP-Growth association rules

## Project structure

```text
app/
  app.py                    # Streamlit entry point
  data_validator.py         # Upload validation
  components/               # Dashboard views
  utils/                    # Background jobs and pipeline bridge
  demo_data/                # Included retail demo data
src/
  main.py                   # Pipeline orchestrator
  cleaning/                 # Data cleaning
  engines/                  # Product and bundle analytics
  metrics/                  # Shared calculation helpers
  config.py                 # Analytics thresholds
```

## Setup

### Prerequisites

- Python 3.10 or newer
- Git

### 1. Clone the repository

```bash
git clone <your-repository-url>
cd Retail-Basket-Analytics-Bundle-Recommendation-Platform
```

### 2. Create and activate a virtual environment

Windows PowerShell:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

macOS/Linux:

```bash
python3 -m venv .venv
source .venv/bin/activate
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Run the dashboard

```bash
streamlit run app/app.py
```

Streamlit will print a local URL, normally `http://localhost:8501`.

### 5. Run the analytics pipeline from the command line (optional)

```bash
python src/main.py
```

To use another CSV and output directory:

```bash
python src/main.py --data path/to/transactions.csv --output output
```

## Input data requirements

Required columns:

| Column | Description |
|---|---|
| `Description` | Product name |
| `Quantity` | Units purchased; positive numeric value |
| `UnitPrice` | Unit price; positive numeric value |
| `InvoiceDate` | Transaction date/time |

Optional columns: `InvoiceNo` and `CustomerID`.

CSV is preferred. Excel files are also supported. The dashboard limits uploads to 8 MB and 5,000 rows for the demo application.

## Analytics outputs

### Product action table

For each product, BasketWise produces:

- product segment;
- average monthly sales;
- recommended stock and reorder point;
- target price range;
- basket penetration;
- demand and price behavior;
- bundle participation.

### Bundle action table

For each recommended product pair, BasketWise produces:

- support: percentage of baskets containing the pair;
- lift: strength of co-purchase relative to chance;
- attach rate: likelihood of purchasing product B when product A is present;
- incremental revenue estimate;
- bundle classification and action label.

## Current scope and limitations

- This is a batch analytics application: it analyzes uploaded files rather than a live retail data feed.
- The project currently uses Pandas DataFrames and temporary local run files; it does not include a database, dbt, Airflow, authentication, or cloud deployment.
- The uploaded-data workflow is intended for demonstration use. Do not upload sensitive or confidential data.
- Association rules identify useful purchasing patterns; they do not prove that one product causes the purchase of another.

## Next steps

- Persist analysis runs and outputs in PostgreSQL.
- Add Docker for consistent local setup.
- Add dbt models and data-quality tests for database transformations.
- Schedule recurring refreshes with Airflow when a recurring data source exists.

## Resume-ready project description

Built BasketWise, a Python and Streamlit retail analytics platform that transforms transaction data into product, inventory, and cross-sell recommendations. Implemented data validation and cleaning with Pandas; product segmentation and demand/price behavior metrics; and FP-Growth association rules to rank bundle opportunities by support, lift, attach rate, and incremental revenue. Delivered an interactive dashboard for product actions, bundle exploration, and hidden opportunity analysis.
