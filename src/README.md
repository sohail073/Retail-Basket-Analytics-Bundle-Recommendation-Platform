# BasketWise — Execution Flow Documentation

## Overview

BasketWise is a comprehensive retail analytics pipeline that processes transaction data through 6 sequential steps:
1. Data Cleaning
2. Product Core Metrics
3. Product Stability Metrics
4. Product Operational Engine
5. Bundle Engine (Apriori + Incremental Revenue)
6. Final Output & Save

The pipeline produces two key outputs:
- **product_action_table.csv** — Product-level insights with actions (stock, pricing, promotion)
- **bundle_action_table.csv** — Bundle recommendations with classification & metrics

---

## Pipeline Architecture

### **Overall Flow**

```
main.py → run_pipeline()
├─ [1/6] data_cleaning.load_and_clean()
├─ [2/6] product_engine.build_product_base()
├─ [3/6] product_engine.build_product_behavior()
├─ [4/6] product_engine.build_product_action_table()
├─ [5/6] bundle_engine functions (5 sub-steps)
└─ [6/6] Final output & save
```

---

## Detailed Function Call Chain

### **[1/6] Data Cleaning** (`data_cleaning.py`)

**Function:** `load_and_clean(path)`

**Operations:**
- Read raw CSV file
- Rename 'Description' → 'Product'
- Clean product names (strip whitespace, convert to uppercase)
- Remove rows with missing Product
- Remove negative/zero quantity rows
- Parse InvoiceDate to datetime
- Create Transaction_ID (from InvoiceNo or CustomerID+Date composite)
- Compute `revenue = Quantity × UnitPrice`
- Create `year_month` period column
- Filter out special products (DOTCOM POSTAGE, PARTY BUNTING)

**Output:** `df_clean` — Clean transaction-level DataFrame with columns:
- Transaction_ID
- Product
- Quantity
- UnitPrice
- revenue
- year_month
- InvoiceDate

---

### **[2/6] Product Core Metrics** (`product_engine.py`)

**Function:** `build_product_base(df_clean)`

**Operations:**
1. **Total Revenue per Product** — Sum of all revenue for each product
2. **Transaction Frequency** — Count of unique transactions per product
3. **Percentile Ranks:**
   - `rev_pct` = Percentile rank of total_revenue
   - `freq_pct` = Percentile rank of frequency
4. **Segment Classification** (via `_segment_product()` helper):
   - **Stars** — High revenue AND high frequency (premium high-movers)
   - **Staples** — Low revenue BUT high frequency (volume drivers)
   - **Niche** — High revenue BUT low frequency (premium slow-movers)
   - **Dead Stock** — Low revenue AND low frequency (not recommended)

**Classification Logic:**
```python
high = SEGMENT_HIGH_PERCENTILE  # e.g., 0.75
if rev_pct >= high and freq_pct >= high:
    return "Stars"
elif rev_pct < high and freq_pct >= high:
    return "Staples"
elif rev_pct >= high and freq_pct < high:
    return "Niche"
else:
    return "Dead Stock"
```

**Output:** `product_base` with columns:
- Product
- total_revenue
- frequency
- rev_pct
- freq_pct
- segment

---

### **[3/6] Product Stability Metrics** (`product_engine.py`)

**Function:** `build_product_behavior(df_clean, product_base)`

**Operations:**
1. **Monthly Aggregation:**
   - Group transactions by product and year_month
   - Calculate monthly quantity sold
   - Calculate average unit price per month

2. **Coefficient of Variation (CV) Computation:**
   - `demand_cv = std(monthly_qty) / mean(monthly_qty)`
   - `price_cv = std(monthly_unit_price) / mean(monthly_unit_price)`

3. **Demand Classification** (via `metrics.classify_demand(cv)`):
   - **Stable Demand** — CV < DEMAND_CV_STABLE (consistent sales)
   - **Fluctuating Demand** — DEMAND_CV_STABLE ≤ CV < DEMAND_CV_FLUCTUATING (moderate variation)
   - **Spiky Demand** — CV ≥ DEMAND_CV_FLUCTUATING (erratic, unpredictable)
   - **Unknown** — CV is NaN

4. **Price Classification** (via `metrics.classify_price(cv)`):
   - **Stable Price** — CV < PRICE_CV_STABLE (consistent pricing)
   - **Moderate Price Change** — PRICE_CV_STABLE ≤ CV < PRICE_CV_MODERATE (controlled variation)
   - **Volatile Price** — CV ≥ PRICE_CV_MODERATE (unstable pricing)
   - **Unknown** — CV is NaN

**Output:** `product_behavior` extends `product_base` with columns:
- demand_cv
- demand_behavior
- price_cv
- price_behavior

---

### **[4/6] Product Operational Engine** (`product_engine.py`)

**Function:** `build_product_action_table(df_clean, product_behavior)`

**Operations:**
1. **Average Monthly Sales** — Mean of monthly sales volume per product
2. **Minimum Stock Level:**
   - `min_stock_level = avg_monthly_sales × STOCK_MULTIPLIER`
   - Safety buffer to prevent stockouts

3. **Reorder Point:**
   - `reorder_point = avg_monthly_sales × (LEAD_TIME_DAYS / DAYS_IN_MONTH)`
   - Accounts for supply chain lead time

4. **Merge Product Behavior** — Add `demand_behavior` and `price_behavior`

5. **Action Recommendations:**
   - **Stock Action** — Based on reorder_point vs current inventory
   - **Pricing Action** — Based on price_behavior classification
   - **Promotion Action** — Based on demand_behavior classification

**Output:** `product_action_table` with columns:
- Product
- segment
- total_revenue
- frequency
- avg_monthly_sales
- min_stock_level
- reorder_point
- demand_behavior
- price_behavior
- stock_action
- pricing_action
- promotion_action

---

### **[5/6] Bundle Engine** (`bundle_engine.py`) — 5 Sub-Steps

#### **Step 5A: Candidate Pruning**

**Function:** `prune_candidates(df_clean)`

**Filters:**
1. **Product Threshold:** Product must appear in ≥ `MIN_TXN` transactions
2. **Basket Size Threshold:** Transaction must contain ≥ `MIN_BASKET_SIZE` distinct products

**Purpose:** Remove rare product combinations and one-item purchases to focus on meaningful baskets.

**Output:** `df_filtered` — Pruned transaction subset

---

#### **Step 5B: Association Rules (Apriori Algorithm)**

**Function:** `build_association_rules(df_filtered)`

**Operations:**
1. **Build Transaction Baskets:**
   - Group by Transaction_ID
   - Create list of products per transaction

2. **Encode to Boolean Matrix:**
   - Use `TransactionEncoder` (mlxtend)

*Later in the flow we compute a **bundle strength score** (`lift × attach_rate × support`) to quickly rank bundles.*
   - Create binary matrix: rows = transactions, columns = products
   - Value = 1 if product in transaction, 0 otherwise

3. **Run Apriori Algorithm:**
   - Find frequent itemsets with `MIN_SUPPORT` threshold
   - Support = P(itemset appears in transactions)
   - Parameters:
     - `min_support` — Minimum frequency threshold (e.g., 0.01 = 1%)
     - `max_len` — Maximum itemset size (e.g., 2 = pairs only)

4. **Extract Association Rules:**
   - Generate rules from frequent itemsets
   - Filter by `MIN_LIFT` threshold
   - Lift = P(A and B) / (P(A) × P(B)) — ratio of observed frequency to expected

5. **Keep 1-to-1 Rules Only:**
   - Antecedents (left side) = 1 item
   - Consequents (right side) = 1 item
   - Result: product_a → product_b recommendations

6. **Extract Product Identifiers:**
   - `product_a` = antecedent product
   - `product_b` = consequent product

**Output:** `rules` DataFrame with columns:
- antecedents
- consequents
- support
- confidence
- lift
- product_a
- product_b

---

#### **Step 5C: Bundle Candidate Creation**

**Function:** `build_bundle_candidates(rules)`

**Operations:**
1. **Select Key Columns:**
   - product_a, product_b, support, confidence, lift

2. **Create Bundle Pair Tuple:**
   - `bundle_pair = (product_a, product_b)` — Unique identifier

3. **Compute Attach Rate:**
   - `attach_rate = confidence`
   - Probability of buying product_b GIVEN product_a was purchased

**Output:** `unique_bundles` with columns:
- product_a
- product_b
- bundle_pair
- support
- confidence
- lift
- attach_rate

---

#### **Step 5D: Bundle Enrichment**

**Function:** `enrich_bundles(unique_bundles, df_clean)`

**Sub-function:** `compute_incremental_revenue_vectorized(unique_bundles, df_clean)`
- Applies `metrics.compute_incremental_revenue(row, df_clean)` to each bundle row

**Incremental Revenue Calculation** (via `metrics.compute_incremental_revenue`):

For each bundle pair (product_a, product_b):

1. **Transactions WITH product_a:**
   - Find all transactions containing product_a
   - Calculate average revenue from product_b in these transactions = `avg_revenue(B | A present)`

2. **Transactions WITHOUT product_a:**
   - Find all transactions NOT containing product_a
   - Calculate average revenue from product_b in these transactions = `avg_revenue(B | A absent)`

3. **Compute Difference:**
   - `incremental_revenue = avg_revenue(B | A present) - avg_revenue(B | A absent)`
   - Positive = bundling drives higher B sales
   - Negative/Zero = bundling has no positive effect

**Bundle Classification** (via `_classify_bundle()` helper):

```python
if incremental_revenue > BUNDLE_HIGH_VALUE_INCREMENTAL_REVENUE AND lift > BUNDLE_HIGH_VALUE_LIFT:
    return "High-Value Bundle"
elif attach_rate > BUNDLE_CROSS_SELL_ATTACH_RATE:
    return "Cross-Sell Bundle"
else:
    return "Weak Bundle"
```

- **High-Value Bundle** — Strong revenue lift with high attachment
- **Cross-Sell Bundle** — Good attachment rate even if revenue modest
- **Weak Bundle** — Poor performance, not recommended

**Output:** `unique_bundles` enriched with columns:
- incremental_revenue
- bundle_type

---

#### **Step 5E: Bundle Action Table**

**Function:** `build_bundle_action_table(unique_bundles, product_behavior, product_action_table)`

**Operations:**

1. **Create Bundle Action Table:**
   - Select core columns: product_a, product_b, bundle_pair, support, lift, attach_rate, incremental_revenue, bundle_type

2. **Enrich Product Action Table:**
   - **Merge product_behavior:** Add price_behavior and demand_behavior
   - **Flag in_bundle:** Mark products that appear in any bundle with `in_bundle = True`

3. **Enrich Bundle Action Table with Product A Attributes:**
   - Merge product_behavior on `product_a`
   - Add columns: segment_A, price_behavior_A, demand_behavior_A

4. **Enrich Bundle Action Table with Product B Attributes:**
   - Merge product_behavior on `product_b`
   - Add columns: segment_B, price_behavior_B, demand_behavior_B

5. **Create Segment Pair Label:**
   - `segment_pair = segment_A + " + " + segment_B`
   - Example: "Stars + Staples"

**Output:**
- `bundle_action_table` with columns:
  - product_a, product_b, bundle_pair
  - support, lift, attach_rate, incremental_revenue, bundle_type
  - segment_A, segment_B, segment_pair
  - price_behavior_A, price_behavior_B
  - demand_behavior_A, demand_behavior_B

- `product_action_table` enriched with:
  - in_bundle (boolean flag)
  - price_behavior, demand_behavior

---

### **[6/6] Final Output** (`main.py`)

**Function:** `run_pipeline()` — Finalization Phase

**Operations:**

1. **Sort Product Action Table:**
   - Sort by `avg_monthly_sales` descending
   - Highest-revenue products first

2. **Sort Bundle Action Table:**
   - Sort by `incremental_revenue` descending
   - Highest-value bundles first

3. **Filter Bundle Action Table:**
   - Remove bundles with `incremental_revenue ≤ 0` (no positive impact)
   - Remove bundles with `bundle_type == "Weak Bundle"` (not recommended)

4. **Create Output Directory:**
   - `mkdir -p output/` if not exists

5. **Save CSVs:**
   - `output/product_action_table.csv`
   - `output/bundle_action_table.csv`

6. **Print Summaries:**
   - Display top 5 products
   - Display top 5 bundles

**Final Output Files:**
- `product_action_table.csv` — Actionable product recommendations
- `bundle_action_table.csv` — Actionable bundle recommendations

---

## Dependency Tree

```
main.py (orchestrator)
│
├─ df_clean (from data_cleaning.load_and_clean)
│  ├─ Used by: product_engine & bundle_engine
│  └─ Contains: Raw cleaned transactions
│
├─ product_engine pipeline:
│  ├─ product_base (from build_product_base)
│  │  └─ Depends on: df_clean
│  │
│  ├─ product_behavior (from build_product_behavior)
│  │  └─ Depends on: df_clean, product_base
│  │
│  └─ product_action_table (from build_product_action_table)
│     └─ Depends on: df_clean, product_behavior
│
├─ bundle_engine pipeline:
│  ├─ df_filtered (from prune_candidates)
│  │  └─ Depends on: df_clean
│  │
│  ├─ rules (from build_association_rules)
│  │  └─ Depends on: df_filtered
│  │
│  ├─ unique_bundles (from build_bundle_candidates)
│  │  └─ Depends on: rules
│  │
│  ├─ unique_bundles enriched (from enrich_bundles)
│  │  └─ Depends on: unique_bundles, df_clean
│  │
│  └─ Final tables (from build_bundle_action_table)
│     └─ Depends on: enriched unique_bundles, product_behavior, product_action_table
│
└─ Output CSVs (from run_pipeline finalization)
   ├─ product_action_table.csv
   └─ bundle_action_table.csv
```

---

## Key Data Transformations Summary

| Step | Input | Processing | Output |
|------|-------|-----------|--------|
| [1/6] | Raw CSV | Clean, parse, normalize | `df_clean` |
| [2/6] | `df_clean` | Revenue & frequency analysis | `product_base` |
| [3/6] | `df_clean`, `product_base` | CV calculations, stability analysis | `product_behavior` |
| [4/6] | `df_clean`, `product_behavior` | Stock, reorder, pricing logic | `product_action_table` |
| [5A] | `df_clean` | Filter by MIN_TXN & MIN_BASKET_SIZE | `df_filtered` |
| [5B] | `df_filtered` | Apriori → association rules | `rules` |
| [5C] | `rules` | Extract pairs, compute attach_rate | `unique_bundles` |
| [5D] | `unique_bundles`, `df_clean` | Incremental revenue + classification | `unique_bundles` (enriched) |
| [5E] | Enriched bundles + behaviors | Merge segment info | Final `bundle_action_table` |
| [6] | Final tables | Sort, filter, save | CSVs in `output/` |

---

## Configuration Parameters

Key thresholds configured in `config.py`:

**Product Segmentation:**
- `SEGMENT_HIGH_PERCENTILE` — Threshold for high/low classification (e.g., 0.75)

**Product Behavior:**
- `DEMAND_CV_STABLE` — CV threshold for stable demand (e.g., 0.3)
- `DEMAND_CV_FLUCTUATING` — CV threshold for fluctuating demand (e.g., 0.8)
- `PRICE_CV_STABLE` — CV threshold for stable price (e.g., 0.1)
- `PRICE_CV_MODERATE` — CV threshold for moderate price change (e.g., 0.3)

**Stock Management:**
- `STOCK_MULTIPLIER` — Safety buffer multiplier for min stock (e.g., 1.5 months)
- `LEAD_TIME_DAYS` — Supply chain lead time (e.g., 7 days)
- `DAYS_IN_MONTH` — Days per month for calculations (e.g., 30)

**Bundle Engine:**
- `MIN_TXN` — Minimum transactions for a product to be considered (e.g., 10)
- `MIN_BASKET_SIZE` — Minimum items per transaction (e.g., 2)
- `MIN_SUPPORT` — Minimum support threshold for Apriori (e.g., 0.01)
- `MAX_LEN` — Maximum itemset size in Apriori (e.g., 2)
- `MIN_LIFT` — Minimum lift threshold for association rules (e.g., 1.2)
- `BUNDLE_HIGH_VALUE_INCREMENTAL_REVENUE` — Threshold for high-value bundles (e.g., $50)
- `BUNDLE_HIGH_VALUE_LIFT` — Minimum lift for high-value classification (e.g., 1.5)
- `BUNDLE_CROSS_SELL_ATTACH_RATE` — Threshold for cross-sell classification (e.g., 0.3)

---

## Usage

### Running the Pipeline

```bash
# From the project root with virtual environment activated
python src/main.py

# With custom data path
python src/main.py --data /path/to/data.csv

# With custom output directory
python src/main.py --data /path/to/data.csv --output ./results
```

### Output Files

- `output/product_action_table.csv` — Product-level insights with actionable recommendations
- `output/bundle_action_table.csv` — Bundle recommendations with classification and metrics

---

## Module Structure

- **main.py** — Pipeline orchestrator, wires all modules together
- **data_cleaning.py** — Raw data ingestion and cleanup
- **product_engine.py** — Product metrics, stability, and operational recommendations
- **bundle_engine.py** — Apriori algorithm, bundle discovery, and enrichment
- **metrics.py** — Pure computation helpers (demand/price classification, incremental revenue)
- **config.py** — All configuration thresholds and constants

---

## Notes

- The pipeline processes transaction-level data and aggregates to product and bundle levels
- All computations are vectorized using pandas for performance
- Bundles with zero or negative incremental revenue are filtered out
- The final output tables are sorted for easy review and prioritization
