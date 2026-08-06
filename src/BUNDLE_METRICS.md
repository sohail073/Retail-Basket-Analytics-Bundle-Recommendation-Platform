# Bundle Metrics Documentation

## Bundle Engine Metrics

All metrics calculated in the bundle discovery and enrichment process.

---

## Association Rules Metrics

These metrics come from the Apriori algorithm applied to transaction baskets.

### **1. Support**

**Type:** Numeric (0.0 to 1.0)

**Formula:**
```
support(A → B) = count(transactions with both A and B) / total transactions
```

**Significance:**
- Measures how frequently the bundle appears
- Range: 0 = never appears, 1 = appears in every transaction
- Example: support = 0.05 means bundle appears in 5% of all transactions
- **High support** (>0.05) = Common bundle, major opportunity
- **Low support** (<0.01) = Rare combination, limited scale
- Context: min_support threshold filters out rare bundles before analysis

**Business Use:**
- Identifies frequently co-purchased pairs
- Stock both products together to meet demand
- Set replenishment cycles to match bundle frequency

---

### **2. Confidence**

**Type:** Numeric (0.0 to 1.0)

**Formula:**
```
confidence(A → B) = count(transactions with A AND B) / count(transactions with A)
```

**Significance:**
- Conditional probability: "If customer buys A, what's the probability they buy B?"
- Directional metric: A → B is different from B → A
- Range: 0 = never together, 1 = always together when A is bought
- Example: confidence = 0.30 means 30% of A buyers also buy B
- **High confidence** (>0.30) = B is natural follow-on to A
- **Low confidence** (<0.10) = Weak association

**Business Use:**
- Product recommendations: "Customers who bought A also bought B"
- Recommendation probability (what % of A buyers to target with B)
- Point-of-sale bundling (bundle B discount when A is in cart)
- Cross-sell targeting accuracy

**Equivalent To:** Attach Rate (confidence is renamed to attach_rate in bundle candidates)

---

### **3. Lift**

**Type:** Numeric (0.0 to ∞)

**Formula:**
```
lift(A → B) = support(A and B) / (support(A) × support(B))
           = confidence(A → B) / support(B)
```

**Significance:**
- Measures strength of association BEYOND random chance
- Ratio of observed frequency to expected frequency
- 1.0 = Independent (no relationship, random co-occurrence)
- >1.0 = Positive association (A buyers prefer B)
- <1.0 = Negative association (substitution, avoidance)
- Example: lift = 2.0 means "bundle is 2x more likely than random"

**Critical Importance:**
- Filters out coincidences (appears frequent just due to overall popularity)
- Identifies REAL dependencies vs statistical noise
- min_lift threshold (e.g., 1.2) ensures meaningful associations
- Without lift filtering, all popular products would bundle

**Interpretation Table:**
| Lift | Meaning | Action |
|------|---------|--------|
| >2.0 | Very strong positive | Must bundle, highest priority |
| 1.5-2.0 | Strong positive | Strong bundle candidate |
| 1.2-1.5 | Moderate positive | Good bundle candidate |
| 1.0 | No association | Skip bundle |
| <1.0 | Negative | Products substitute, don't bundle |

**Business Use:**
- Identify TRUE product affinities (not just popularity)
- Avoid bundling substitutes (e.g., paper napkins + cloth napkins)
- Prioritize high-lift bundles in recommendations
- Lift > min_lift_threshold ensures quality bundles

---

## Bundle Enrichment Metrics

Added after rules are generated to quantify business impact.

### **4. Incremental Revenue**

**Type:** Numeric (currency units, can be positive/negative)

**Formula:**
```
incremental_revenue = avg_revenue(B | A present) - avg_revenue(B | A absent)

Where:
- avg_revenue(B | A present) = average revenue from B in transactions containing A
- avg_revenue(B | A absent) = average revenue from B in transactions WITHOUT A
```

**Significance:**
- Measures revenue lift from bundling A with B
- Quantifieshier value creation from the bundle
- **Positive** (>$0) = A customers spend more on B
- **Zero** (≈$0) = No revenue change
- **Negative** (<$0) = A customers spend less on B (cannibalization)
- Dollar amount = exact revenue impact

**Example:**
```
Product A = Coffee Maker ($50)
Product B = Coffee Beans ($8/bag)

Analysis:
  Txns with Coffee Maker → Avg Coffee Beans spend = $35 total (4-5 bags)
  Txns without Coffee Maker → Avg Coffee Beans spend = $8 total (1 bag)

  Incremental Revenue = $35 - $8 = $27

Interpretation:
  Coffee maker buyers spend $27 MORE on beans
  Coffee makers drive $27 of incremental bean sales
  Strong bundling opportunity!
```

**Business Use:**
- Direct revenue impact measurement
- Identify bundles that increase customer spending
- Calculate bundle profitability (revenue lift - promotion cost)
- Optimize bundle pricing to capture incremental value
- Detect upsell and cross-sell opportunities

---

### **5. Attach Rate**

**Type:** Numeric (0.0 to 1.0)

**Alternative Name:** Confidence (same metric)

**Significance:**
- Probability of buying B if A was purchased
- 0.30 = 30% of A buyers also buy B
- Used in bundle recommendations and marketing
- Higher attach rate = more reliable bundle

**Business Use:**
- Target bundle promotions to A buyers
- Set bundle discount to convert non-attchers
- Forecast how many B sales from A unit sales

---

## Bundle Classification Metrics

Categorical labels based on revenue and association strength.

### **6. Bundle Type**

**Type:** Categorical (High-Value | Cross-Sell | Weak)

**Classification Logic:**
```python
if incremental_revenue > THRESHOLD_REV AND lift > THRESHOLD_LIFT:
    return "High-Value Bundle"
elif attach_rate > THRESHOLD_ATTACH:
    return "Cross-Sell Bundle"
else:
    return "Weak Bundle"
```

**Categories:**

#### **High-Value Bundle**
- **Criteria:** High incremental revenue AND high lift
- **Meaning:** Strong revenue drivers with true affinity
- **Actions:** Feature prominently, premium pricing, bundled packaging
- **Example:** Coffee maker + Premium beans bundle

#### **Cross-Sell Bundle**
- **Criteria:** Moderate/strong attach rate (confidence >threshold)
- **Meaning:** Products naturally bought together but not revenue-explosive
- **Actions:** Point-of-sale recommendations, email marketing, cart suggestio
- **Example:** Shirt + matching belt

#### **Weak Bundle**
- **Criteria:** Low on all dimensions
- **Meaning:** No compelling reason to bundle
- **Actions:** Skip bundle, sell separately, monitor
- **Example:** Two unrelated categories with low affinity

---

## Segment Pair Metrics

Combinations of product segments in bundles.

### **7. Segment A & B**

**Type:** Categorical (Stars | Staples | Niche | Dead Stock)

**Significance:**
- Product segments of bundle components
- Indicates strategic maturity of each product

**Strong Combinations:**
- Stars + Stars = Premium bundle, high revenue potential
- Stars + Staples = Volume + margin, balanced portfolio
- Staples + Staples = Regular rotation, steady income

**Weak Combinations:**
- Dead Stock + Dead Stock = Avoid, clearance only
- Niche + Niche = Limited audience, premium only

---

### **8. Segment Pair (Label)**

**Type:** Text (e.g., "Stars + Staples")

**Significance:**
- Human-readable bundle classification
- Quick strategic assessment of bundle quality

**Examples:**
- "Stars + Stars" = Premium bundle, high priority
- "Staples + Staples" = Essential bundle, volume play
- "Niche + Niche" = Exclusive bundle, targeted marketing

---

## Price & Demand Behavior (Product-Level)

From product_behavior, merged into bundle analysis.

### **9. Price Behavior A & B**

**Type:** Categorical (Stable Price | Moderate Price Change | Volatile Price)

**Significance in Bundles:**
- Indicates pricing flexibility for bundle
- Volatile price products = can adjust bundle pricing easily
- Stable price products = harder to change bundle price

**Bundle Strategy:**
- Volatile + Volatile = Dynamic bundle pricing easy
- Stable + Stable = Lock bundle at fixed price
- Mixed = Bundle at average of ranges

---

### **10. Demand Behavior A & B**

**Type:** Categorical (Stable Demand | Fluctuating Demand | Spiky Demand)

**Significance in Bundles:**
- Indicates inventory coordination needs
- Both stable = Easy bundled stock management
- One spiky = Higher safety stock needed for bundle

**Stock Coordination:**
- Stable + Stable = Standard bundled orders
- Stable + Spiky = Lead spiky product but stock stable as backup
- Spiky + Spiky = Higher safety stock, seasonal bundling

---

## Summary Table: All Bundle Metrics

| Metric | Type | Range | Significance | Threshold |
|--------|------|-------|--------------|-----------|
| **support** | Numeric | 0.0-1.0 | Frequency of bundle | >0.01 |
| **confidence** | Numeric | 0.0-1.0 | Conditional probability | >0.10 |
| **lift** | Numeric | 0.0-∞ | Association strength | >1.2 |
| **incremental_revenue** | Numeric | -∞ to +∞ | Revenue lift in $$ | >$0 |
| **attach_rate** | Numeric | 0.0-1.0 | % buying together | >0.30 |
| **bundle_type** | Categorical | 3 classes | Classification | High/Cross/Weak |
| **segment_A/B** | Categorical | 4 classes | Product type | Stars/Staples/Niche/Dead |
| **segment_pair** | Text | N/A | Readable label | Strategic assessment |
| **price_behavior_A/B** | Categorical | 3 classes | Price stability | Pricing flexibility |
| **demand_behavior_A/B** | Categorical | 3 classes | Demand predictability | Stock coordination |

---

## How Metrics Combine for Decision-Making

### **Example 1: Coffee Maker + Coffee Beans**
```
support = 0.04 (4% of transactions)
confidence = 0.60 (60% of makers buyers buy beans)
lift = 3.5 (3.5x more likely than random)
incremental_revenue = $27 (average)
attach_rate = 0.60 (same as confidence)
bundle_type = "High-Value Bundle"
segment_pair = "Stars + Staples" (maker=stars, beans=staples)

Decision: 
✓ Feature prominently, create bundle offering
✓ Dynamic pricing within target ranges
✓ Coordinate stock (bundle them at distribution)
✓ Premium packaging to justify bundle price
```

### **Example 2: Apples + Oranges**
```
support = 0.25 (25% of transactions - both very common)
confidence = 0.30 (30% of apple buyers buy oranges)
lift = 0.95 (slightly LESS likely than random!)
incremental_revenue = -$2 (negative!)
attach_rate = 0.30
bundle_type = "Weak Bundle"
segment_pair = "Stars + Stars" (both popular)

Decision:
✗ DON'T bundle despite both being popular
✗ High lift filter prevented false positive
✗ Negative incremental revenue signals substitution
✗ Sell separately, recommend contextually only
```

---

## Key Takeaway

**Lift is the guardian against false positives.** Without it, all popular products would appear bundled together. Lift ensures we find TRUE affinities, not just statistical accidents.
