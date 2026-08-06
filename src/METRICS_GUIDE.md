# Product Action Table — Metrics Guide

## Overview

The **product_action_table.csv** contains comprehensive metrics for each product in your inventory. These metrics help you make data-driven decisions about stock management, pricing, promotions, and product strategy.

---

## Metrics Explained

### **1. Product (Column: Product)**

**What it is:** The unique product identifier/name

**Significance:** Identifies which product the metrics belong to

**Example:** "POPCORN HOLDER", "JUMBO BAG RED RETROSPOT"

---

### **2. Segment (Column: segment)**

**What it is:** Strategic classification based on revenue and sales frequency

**Calculation:** Two-step process:
1. Compute percentile ranks for revenue and frequency
2. Classify using high/low thresholds (default: 75th percentile)

**Categories:**

| Segment | Revenue | Frequency | Interpretation | Strategy |
|---------|---------|-----------|-----------------|----------|
| **Stars** | High ⬆️ | High ⬆️ | Premium high-volume sellers | Focus: Maintain stock, optimize pricing, bundle opportunities |
| **Staples** | Low ⬇️ | High ⬆️ | Volume drivers, steady performers | Focus: Reliable supply, cost efficiency, loyalty programs |
| **Niche** | High ⬆️ | Low ⬇️ | Premium slow-movers | Focus: Premium pricing, targeted marketing, exclusivity |
| **Dead Stock** | Low ⬇️ | Low ⬇️ | Poor performers | Focus: Clearance, discontinuation, or repositioning |

**Example from data:**
- "POPCORN HOLDER" = **Stars** (high revenue, high frequency)
- "CAME CODED AS 20713" = **Dead Stock** (low on both dimensions)

---

### **3. Avg Monthly Sales (Column: avg_monthly_sales)**

**What it is:** Average monthly sales in currency units (e.g., $)

**Formula:**
```
avg_monthly_sales = Total Revenue / Number of Months
```

**Significance:**
- Baseline revenue prediction per month
- Used to calculate stock levels and reorder points
- Helps forecast cash flow

**Example:**
- "POPCORN HOLDER" = $5,251.57/month → This product generates $5,251 in revenue monthly on average

---

### **4. Recommended Stock (Column: recommended_stock)**

**What it is:** Minimum inventory level to maintain

**Formula:**
```
recommended_stock = avg_monthly_sales × STOCK_MULTIPLIER
(where STOCK_MULTIPLIER is typically 1.2-1.5 months of supply)
```

**Significance:**
- Prevents stockouts during normal demand
- Safety buffer for unexpected demand spikes
- Balances holding costs vs. sales loss

**Example:**
- "POPCORN HOLDER" = $5,252 recommended stock
- If avg_monthly_sales = $5,251.57, this means ~1 month of stock on hand

---

### **5. Reorder Point (Column: reorder_point)**

**What it is:** Inventory level at which to reorder from supplier

**Formula:**
```
reorder_point = avg_monthly_sales × (LEAD_TIME_DAYS / DAYS_IN_MONTH)
(e.g., 7-day lead time / 30 days = 0.23 months)
```

**Significance:**
- Accounts for supply chain delay
- Places order BEFORE stock runs out
- Prevents stockouts due to lead time

**Example:**
- "POPCORN HOLDER" reorder_point = $1,225
- If lead time is 7 days and avg monthly sales is $5,251.57:
  - Daily sales = $5,251.57 / 30 = $175.05/day
  - 7 days of sales = $1,225 ← This is when to reorder

**Timeline visually:**
```
Reorder Point         Current Stock       Recommended Stock
    (Place Order)     (varies daily)        (minimum level)
        ↓                  ↓                      ↓
    $1,225            $2,000-$6,000           $5,252
        |←── Lead Time ──→|
        |←─ This is when product arrives
```

---

### **6. Target Price Range (Column: target_price_range)**

**What it is:** Recommended pricing band based on demand and price stability

**Format:** "MIN – MAX" (e.g., "0.62 – 1.42")

**How it's calculated:**
- **Base price** = Average historical unit price
- **Min** = Base × (1 - adjustment factor based on price volatility)
- **Max** = Base × (1 + adjustment factor based on price volatility)

**Significance:**
- Volatile Price products → Wider range (more flexibility)
- Stable Price products → Narrower range (consistency)
- Helps optimize revenue without losing customers

**Example:**
- "POPCORN HOLDER" = $0.62 – $1.42
  - You can confidently price between $0.62-$1.42
  - Don't go below $0.62 (lose margin)
  - Don't go above $1.42 (lose sales due to volatility)

---

### **7. Basket Penetration (Column: basket_penetration)**

**What it is:** Percentage of transactions that include this product

**Formula:**
```
basket_penetration = (Txns with this product / Total txns) × 100%
```

**Range:** 0.0 to 1.0 (or 0% to 100%)

**Significance:**
- Shows how frequently product appears in customer baskets
- High penetration = Core product customers rely on
- Low penetration = Niche or specialty item

**Example from data:**
```
"JUMBO BAG RED RETROSPOT"        = 0.1024 (10.24% of all transactions)
"PAPER CRAFT, LITTLE BIRDIE"     = 0.00005 (0.005% - very rare)
```

**Interpretation:**
- 10%+ = Core product, high visibility
- 1-10% = Regular product, moderate importance
- <1% = Niche product, specialty item

---

### **8. Price Behavior (Column: price_behavior)**

**What it is:** Stability classification of unit price over time

**Calculation:** Coefficient of Variation (CV) of unit prices:
```
price_cv = std_dev(unit_prices) / mean(unit_prices)

If price_cv < 0.1      → "Stable Price"
If 0.1 ≤ price_cv < 0.3 → "Moderate Price Change"
If price_cv ≥ 0.3      → "Volatile Price"
If no data             → "Unknown"
```

**Categories:**

| Category | CV Range | Meaning | Action |
|----------|----------|---------|--------|
| **Stable Price** | <0.1 | Price stays consistent | Lock pricing, customers expect consistency |
| **Moderate Price Change** | 0.1-0.3 | Some variation, but controlled | Can adjust prices seasonally |
| **Volatile Price** | >0.3 | Prices fluctuate significantly | Use wider target price band, dynamic pricing |
| **Unknown** | N/A | Not enough data | Avoid pricing decisions until data available |

**Example:**
- "JUMBO BAG RED RETROSPOT" = **Volatile Price**
  - Unit prices vary significantly across time
  - Use wider pricing band ($1.59 – $3.38)
  - May be due to bulk discounts, promotional pricing, or supplier variations

---

### **9. Demand Behavior (Column: demand_behavior)**

**What it is:** Stability classification of sales volume over time

**Calculation:** Coefficient of Variation (CV) of monthly quantities sold:
```
demand_cv = std_dev(monthly_quantities) / mean(monthly_quantities)

If demand_cv < 0.3      → "Stable Demand"
If 0.3 ≤ demand_cv < 0.8 → "Fluctuating Demand"
If demand_cv ≥ 0.8      → "Spiky Demand"
If no data              → "Unknown"
```

**Categories:**

| Category | CV Range | Meaning | Action |
|----------|----------|---------|--------|
| **Stable Demand** | <0.3 | Predictable, consistent sales | Simple forecasting, fixed stock levels, just-in-time ordering |
| **Fluctuating Demand** | 0.3-0.8 | Regular variation, seasonal patterns | Adjust stock before peak seasons, flexible reordering |
| **Spiky Demand** | >0.8 | Erratic, unpredictable shocks | Higher safety stock, promotions, buffer inventory |
| **Unknown** | N/A | Not enough data | Monitor before making decisions |

**Example:**
- "POPCORN HOLDER" = **Fluctuating Demand**
  - Sales vary month-to-month but follow patterns
  - Likely seasonal (more in summer, holidays, etc.)
  - Action: Build stock before peak seasons, reduce before low seasons

- "RABBIT NIGHT LIGHT" = **Spiky Demand**
  - Sales spike unpredictably
  - May be affected by viral trends, influencer mentions, or external events
  - Action: Keep higher safety stock, aggressive marketing when possible

---

### **10. In Bundle (Column: in_bundle)**

**What it is:** Boolean flag indicating if product appears in any recommended bundle

**Values:**
- `True` = Product is part of a cross-sell or high-value bundle
- `False` = Product has no bundle recommendation

**Significance:**
- Bundled products should be promoted together
- Can increase average transaction value
- Helps with inventory planning (coordinate stock with bundle partners)

**Example:**
- "POPCORN HOLDER" = **True**
  - Part of a recommended bundle
  - Should be displayed/recommended with its bundle partner
  
- "MINI PAINT SET VINTAGE" = **False**
  - No strong bundle opportunity found
  - Sell as standalone

---

## How Metrics Work Together

### **Stock Management Example:**

Consider **"POPCORN HOLDER"** (Stars segment):

```
1. Avg Monthly Sales = $5,251.57
   ✓ High revenue generator, should be well-stocked

2. Recommended Stock = $5,252
   ✓ Keep ~1 month of inventory on hand

3. Reorder Point = $1,225
   ✓ When inventory drops to $1,225, place new order
   ✓ With 7-day lead time, you have enough to cover demand

Timeline:
─────────────────────────────────────────
Today: Inventory = $5,252 (full)
Day 7: Inventory = $3,500 (daily sales = ~$175)
Day 14: Inventory = $1,750 (place order here - approaching reorder point)
Day 21: New stock arrives! Inventory back to $5,252
```

---

### **Pricing Example:**

Consider **"JUMBO BAG RED RETROSPOT"** (Stars segment):

```
Current Data:
• Volatile Price: Range prices frequently
• Target Price Range: $1.59 – $3.38
• Demand: Stable (predictable sales)

Strategy:
• Weekday: Price at $1.59 (lower) → Drive penetration
• Weekend/Holiday: Price at $3.38 (higher) → Capture willingness to pay
• Basket Penetration = 10.2% → Already popular, grows with visibility

Action: Use dynamic pricing within $1.59-$3.38 range
```

---

### **Promotion Example:**

Consider **"RABBIT NIGHT LIGHT"** (Stars segment):

```
Current Data:
• Demand: Spiky (unpredictable peaks)
• In Bundle: True (part of bundle)
• Basket Penetration: 5% (moderate)

Strategy:
• Keep higher-than-normal safety stock
• Create bundle promotions with bundle partner
• Run targeted ads before suspected peak times
• Use as bundle "hero" product to drive complementary sales

Action: Bundle marketing + higher stock buffer
```

---

## Quick Reference: Decision Matrix

| Metric | High Value | Action |
|--------|-----------|--------|
| **avg_monthly_sales** | > $5,000 | Priority stock, optimize pricing |
| **recommended_stock** | Stock at this level | Maintain this as minimum |
| **reorder_point** | Monitor daily | Automate reorders at this level |
| **target_price_range** | Stay within bounds | Frame discounts/premiums here |
| **basket_penetration** | > 5% | Core product, promote bundle |
| **Price: Stable** | <CV 0.1 | Fixed pricing strategy |
| **Price: Volatile** | >CV 0.3 | Dynamic pricing, wider bandwidth |
| **Demand: Stable** | <CV 0.3 | Predictable, simple forecasting |
| **Demand: Volatile** | >CV 0.3 | Higher safety stock needed |
| **in_bundle: True** | Bundle product | Cross-promote, coordinate stock |

---

## Summary

The metrics in **product_action_table.csv** answer key business questions:

| Question | Metric | Answer |
|----------|--------|--------|
| What type of product is this? | Segment | Stars/Staples/Niche/Dead Stock |
| How much does it sell? | avg_monthly_sales | Revenue baseline |
| How much stock do I need? | recommended_stock | Min inventory level |
| When do I reorder? | reorder_point | Reorder trigger level |
| What price should I charge? | target_price_range | Min-Max recommendation |
| How popular is it? | basket_penetration | % of transactions |
| Is pricing stable? | price_behavior | Stable/Moderate/Volatile |
| Is demand predictable? | demand_behavior | Stable/Fluctuating/Spiky |
| Should I bundle it? | in_bundle | Yes/No recommendation |

These metrics combine to give you a **complete operational playbook** for each product in your inventory.
