# =============================================================================
# bundle_engine.py — Bundle Engine
# Extracted from Section 5 of bundle_engine_v2.ipynb
#
# Input  : df_clean (from data_cleaning.py)
#          product_behavior (from product_engine.py)
# Output : bundle_action_table
# =============================================================================

import pandas as pd
from mlxtend.frequent_patterns import fpgrowth, association_rules
from mlxtend.preprocessing import TransactionEncoder

import config
from config import (
    MIN_BASKET_SIZE,
    MAX_LEN,
    MIN_LIFT,
    BUNDLE_UPLIFT_PERCENT_THRESHOLD,
    BUNDLE_HIGH_VALUE_LIFT,
    BUNDLE_CROSS_SELL_ATTACH_RATE,
)
from metrics.metrics import compute_incremental_revenue_vectorized   

# =============================================================================
# Step 1 — Candidate Pruning
# =============================================================================

def prune_candidates(df_clean: pd.DataFrame, min_txn: int | None = None) -> pd.DataFrame:
    """
    Remove rare products and thin transactions before running Apriori.

    Rules applied (unchanged from notebook):
        - Product must appear in at least MIN_TXN transactions
        - Transaction must contain at least MIN_BASKET_SIZE distinct products

    Parameters
    ----------
    df_clean : pd.DataFrame
        Cleaned transaction DataFrame from data_cleaning.py.

    Returns
    -------
    pd.DataFrame
        df_filtered — pruned subset of df_clean.
    """
    # Products that meet minimum transaction threshold
    product_txn_counts = (
        df_clean.groupby("Product")["Transaction_ID"]
        .nunique()
    )
    effective_min_txn = config.MIN_TXN if min_txn is None else min_txn
    valid_products = product_txn_counts[
        product_txn_counts >= effective_min_txn
    ].index

    df_filtered = df_clean[
        df_clean["Product"].isin(valid_products)
    ].copy()

    # Transactions with at least min_basket_size distinct products
    txn_product_counts = (
        df_filtered.groupby("Transaction_ID")["Product"]
        .nunique()
    )
    valid_txns = txn_product_counts[
        txn_product_counts >= MIN_BASKET_SIZE
    ].index

    df_filtered = df_filtered[
        df_filtered["Transaction_ID"].isin(valid_txns)
    ]

    return df_filtered


# =============================================================================
# Step 2 — Build Transaction Matrix & Run Apriori
# =============================================================================

def build_association_rules(df_filtered: pd.DataFrame) -> pd.DataFrame:
    """
    Build the transaction basket matrix, run Apriori, and extract
    1-to-1 association rules filtered by lift.

    Parameters
    ----------
    df_filtered : pd.DataFrame
        Pruned transaction DataFrame from prune_candidates().

    Returns
    -------
    pd.DataFrame
        rules — association rules with product_a, product_b extracted.
    """
    # Build basket list per transaction
    df_bundle = (
        df_filtered.groupby("Transaction_ID")["Product"]
        .apply(list)
        .reset_index(name="basket")
    )

    # Encode into boolean matrix
    te = TransactionEncoder()
    te_array = te.fit(df_bundle["basket"]).transform(df_bundle["basket"])
    df_matrix = pd.DataFrame(te_array, columns=te.columns_)

    # Run fpgrowth(Apriori)
    frequent_itemsets = fpgrowth(
        df_matrix,
        min_support=config.MIN_SUPPORT,
        use_colnames=True,
        max_len=MAX_LEN,
    )

    # Association rules (lift-based)
    rules = association_rules(
        frequent_itemsets,
        metric="lift",
        min_threshold=MIN_LIFT,
    )

    # Keep only 1-to-1 rules
    rules = rules[
        (rules["antecedents"].apply(len) == 1) &
        (rules["consequents"].apply(len) == 1)
    ].copy()

    # Extract product_a and product_b
    rules["product_a"] = rules["antecedents"].apply(lambda x: next(iter(x)))
    rules["product_b"] = rules["consequents"].apply(lambda x: next(iter(x)))

    return rules


# =============================================================================
# Step 3 — Build Bundle Candidates
# =============================================================================

def build_bundle_candidates(rules: pd.DataFrame) -> pd.DataFrame:
    """
    Extract unique bundle pairs with support, confidence, lift,
    bundle_pair tuple, and attach_rate from association rules.

    Parameters
    ----------
    rules : pd.DataFrame
        Output of build_association_rules().

    Returns
    -------
    pd.DataFrame
        unique_bundles with columns:
        product_a, product_b, support, confidence, lift,
        bundle_pair, attach_rate
    """
    unique_bundles = rules[[
        "product_a",
        "product_b",
        "support",
        "confidence",
        "lift",
    ]].copy()

    unique_bundles["bundle_pair"] = list(
        zip(unique_bundles["product_a"], unique_bundles["product_b"])
    )

    # Attach rate = confidence
    unique_bundles["attach_rate"] = unique_bundles["confidence"]

    # Compute bundle strength score for quick ranking
    # score = lift * attach_rate * support (as suggested by owner)
    unique_bundles["score"] = (
        unique_bundles["lift"] *
        unique_bundles["attach_rate"] *
        unique_bundles["support"]
    )

    return unique_bundles


# =============================================================================
# Step 4 — Compute Incremental Revenue & Classify Bundles
# =============================================================================

def enrich_bundles(
    unique_bundles: pd.DataFrame,
    df_clean: pd.DataFrame,
) -> pd.DataFrame:
    """
    Add incremental revenue and bundle type classification to bundle candidates.

    Parameters
    ----------
    unique_bundles : pd.DataFrame
        Output of build_bundle_candidates().
    df_clean : pd.DataFrame
        Cleaned transaction DataFrame from data_cleaning.py.

    Returns
    -------
    pd.DataFrame
        unique_bundles extended with incremental_revenue and bundle_type.
    """
    # Directly call vectorized function from metrics.py — no wrapper, no apply()
    unique_bundles["incremental_revenue"] = compute_incremental_revenue_vectorized(
        unique_bundles, df_clean
    )

    # Calculate average base revenue of product A for percentage uplift calculation
    product_a_revenue = df_clean.groupby("Product")["revenue"].sum()
    product_a_txn_count = df_clean.groupby("Product")["Transaction_ID"].nunique()
    base_avg_revenue = (product_a_revenue / product_a_txn_count).to_dict()

    unique_bundles["average_base_revenue"] = unique_bundles["product_a"].map(base_avg_revenue)
    
    # Avoid division by zero
    unique_bundles["revenue_uplift_pct"] = (
        unique_bundles["incremental_revenue"] / 
        unique_bundles["average_base_revenue"].replace(0, pd.NA)
    ).fillna(0)

    # Bundle classification
    unique_bundles["bundle_type"] = unique_bundles.apply(
        _classify_bundle, axis=1
    )

    return unique_bundles


def _classify_bundle(row: pd.Series) -> str:
    """Classify a bundle row based on revenue uplift percentage, lift, and attach rate."""
    if row["revenue_uplift_pct"] > BUNDLE_UPLIFT_PERCENT_THRESHOLD and \
       row["lift"] > BUNDLE_HIGH_VALUE_LIFT:
        return "High-Value Bundle"
    elif row["attach_rate"] > BUNDLE_CROSS_SELL_ATTACH_RATE:
        return "Cross-Sell Bundle"
    else:
        return "Weak Bundle"


# =============================================================================
# Step 5 — Build Bundle Action Table
# =============================================================================

def build_bundle_action_table(
    unique_bundles: pd.DataFrame,
    product_behavior: pd.DataFrame,
    product_action_table: pd.DataFrame,
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """
    Produce the final bundle_action_table and enrich product_action_table
    with behavior columns and in_bundle flag.

    Parameters
    ----------
    unique_bundles : pd.DataFrame
        Output of enrich_bundles().
    product_behavior : pd.DataFrame
        Output of build_product_behavior() from product_engine.py.
    product_action_table : pd.DataFrame
        Output of build_product_action_table() from product_engine.py.

    Returns
    -------
    tuple[pd.DataFrame, pd.DataFrame]
        (bundle_action_table, product_action_table)
        Both are enriched and ready for final output.
    """
    bundle_action_table = unique_bundles[[
        "product_a",
        "product_b",
        "bundle_pair",
        "support",
        "lift",
        "attach_rate",
        "score",
        "incremental_revenue",
        "bundle_type",
    ]].copy()

    # --- Enrich product_action_table ---

    # Add price_behavior and demand_behavior
    product_action_table = product_action_table.merge(
        product_behavior[["Product", "price_behavior", "demand_behavior"]],
        on="Product",
        how="left",
    )

    # Add in_bundle flag
    bundles_exploded = pd.concat([
        bundle_action_table[["product_a"]].rename(columns={"product_a": "Product"}),
        bundle_action_table[["product_b"]].rename(columns={"product_b": "Product"}),
    ])
    product_action_table["in_bundle"] = product_action_table["Product"].isin(
        bundles_exploded["Product"]
    )

    # --- Enrich bundle_action_table with segment + behavior for Product A ---
    bundle_action_table = bundle_action_table.merge(
        product_behavior[["Product", "segment", "price_behavior", "demand_behavior"]],
        left_on="product_a",
        right_on="Product",
        how="left",
    )
    bundle_action_table = bundle_action_table.rename(columns={
        "segment":          "segment_A",
        "price_behavior":   "price_behavior_A",
        "demand_behavior":  "demand_behavior_A",
    }).drop(columns=["Product"])

    # --- Enrich bundle_action_table with segment + behavior for Product B ---
    bundle_action_table = bundle_action_table.merge(
        product_behavior[["Product", "segment", "price_behavior", "demand_behavior"]],
        left_on="product_b",
        right_on="Product",
        how="left",
        suffixes=("_A_temp", "_B"),
    )
    bundle_action_table = bundle_action_table.rename(columns={
        "segment":          "segment_B",
        "price_behavior":   "price_behavior_B",
        "demand_behavior":  "demand_behavior_B",
    }).drop(columns=["Product"])

    # Segment pair label
    bundle_action_table["segment_pair"] = (
        bundle_action_table["segment_A"] + " + " +
        bundle_action_table["segment_B"]
    )

    return bundle_action_table, product_action_table
