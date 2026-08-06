# =============================================================================
# config.py — Central Configuration
# All hardcoded constants extracted from bundle_engine_v2.ipynb
# =============================================================================
import os
from pathlib import Path

# -----------------------------------------------------------------------------
# Data
# -----------------------------------------------------------------------------
# Resolve base path for relative lookups
BASE_DIR = Path(__file__).parent.parent
DATA_PATH = BASE_DIR / "app" / "demo_data" / "online_retail.csv"

# -----------------------------------------------------------------------------
# Bundle Engine — Candidate Pruning
# -----------------------------------------------------------------------------# Data thresholds
MIN_TXN = 100
MIN_SUPPORT = 0.01
MIN_BASKET_SIZE = 3     # Transaction must have at least this many products

# -----------------------------------------------------------------------------
# Bundle Engine — Apriori
# -----------------------------------------------------------------------------
MAX_LEN = 2
MIN_LIFT = 1.0

# -----------------------------------------------------------------------------
# Bundle Classification Thresholds
# -----------------------------------------------------------------------------
BUNDLE_UPLIFT_PERCENT_THRESHOLD = 0.15       # percentage uplift > this
BUNDLE_HIGH_VALUE_LIFT = 2                   # lift > this
BUNDLE_CROSS_SELL_ATTACH_RATE = 0.3          # attach_rate > this

# -----------------------------------------------------------------------------
# Product Segmentation Thresholds (percentile cutoff)
# -----------------------------------------------------------------------------
SEGMENT_HIGH_PERCENTILE = 0.7    # rev_pct >= 0.7 AND freq_pct >= 0.7 → Stars
                                  # rev_pct < 0.7  AND freq_pct >= 0.7 → Staples
                                  # rev_pct >= 0.7 AND freq_pct < 0.7  → Niche
                                  # both < 0.7                         → Dead Stock

# -----------------------------------------------------------------------------
# Operational Engine
# -----------------------------------------------------------------------------
LEAD_TIME_DAYS = 7           # Used for reorder point calculation
DAYS_IN_MONTH = 30           # Used to convert monthly → daily sales
MIN_REORDER_POINT = 1        # Floor for reorder point (clip lower bound)

# Stock multiplier by demand behavior
STOCK_MULTIPLIER = {
    "Stable Demand":     1.2,
    "Fluctuating Demand": 1.0,
    "Spiky Demand":      0.7,
    "Steady Low Volume": 0.9,
    "Variable Low Volume": 0.8,
    "Spiky Low Volume": 0.7,
}

# Low-volume demand classification guardrails
LOW_VOLUME_MONTH_THRESHOLD = 2
LOW_VOLUME_MEAN_QTY_PERCENTILE = 0.35
LOW_VOLUME_CV_STEADY = 0.5
LOW_VOLUME_CV_SPIKY = 1.2
