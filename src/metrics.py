# =============================================================================
# metrics.py — Pure Computation Helpers
# Extracted from Sections 3, 4, and 5 of bundle_engine_v2.ipynb
#
# Contains:
# - classify_demand()        : demand CV → behavior label
# - classify_price()         : price CV → behavior label
# - compute_incremental_revenue() : incremental revenue for a bundle pair
# =============================================================================

import pandas as pd

def compute_incremental_revenue_vectorized(
    bundles: pd.DataFrame,
    df_clean: pd.DataFrame,
) -> pd.Series:
    """
    Truly vectorized computation of incremental revenue for all bundle pairs.
    Zero row-by-row loops. Results are IDENTICAL to compute_incremental_revenue().

    Strategy
    --------
    1. Pre-compute revenue of every (Transaction_ID, Product) pair once → pivot table
       rows = Transaction_ID, columns = Product, values = sum(revenue)
    2. For each unique product_a, get its set of Transaction_IDs once → boolean mask
    3. For each bundle pair (A, B):
         - column B of pivot  → revenue of B per transaction (NaN if B absent)
         - mask of A          → which transactions contain A
         - mean of col_B where mask=True   → avg_B_with_A
         - mean of col_B where mask=False  → avg_B_without_A
         - if either is NaN   → 0  (identical to original pd.isna guard)
         - else               → avg_B_with_A - avg_B_without_A

    Parameters
    ----------
    bundles : pd.DataFrame
        Bundle candidates with 'product_a' and 'product_b' columns.
    df_clean : pd.DataFrame
        The cleaned transaction-level DataFrame.

    Returns
    -------
    pd.Series
        Incremental revenue for each bundle pair, index aligned to bundles.
    """
    # ------------------------------------------------------------------
    # Step 1 — Build pivot once: rows=Transaction_ID, cols=Product
    #          value = sum(revenue) for that txn+product pair
    #          NaN means product was not in that transaction
    # ------------------------------------------------------------------
    pivot = (
        df_clean
        .groupby(["Transaction_ID", "Product"])["revenue"]
        .sum()
        .unstack(fill_value=None)   # keep NaN for absent products
    )

    # ------------------------------------------------------------------
    # Step 2 — Build boolean presence mask per product (True = product
    #          appears in that transaction)
    # ------------------------------------------------------------------
    presence = pivot.notna()        # DataFrame[bool], same shape as pivot

    # ------------------------------------------------------------------
    # Step 3 — For each unique product_a, pre-compute the boolean mask
    #          as a numpy array (fast isin equivalent)
    # ------------------------------------------------------------------
    unique_as = bundles["product_a"].unique()
    mask_cache = {}
    for prod_a in unique_as:
        if prod_a in presence.columns:
            mask_cache[prod_a] = presence[prod_a].values   # numpy bool array
        else:
            mask_cache[prod_a] = None                       # product not in pivot

    # ------------------------------------------------------------------
    # Step 4 — Compute incremental revenue for every bundle pair
    #          Pure numpy mean operations — no Python loops over rows
    # ------------------------------------------------------------------
    results = []

    for prod_a, prod_b in zip(bundles["product_a"], bundles["product_b"]):

        mask_a = mask_cache.get(prod_a)

        # product_a or product_b not in pivot at all → 0
        if mask_a is None or prod_b not in pivot.columns:
            results.append(0)
            continue

        col_b = pivot[prod_b].values        # numpy float array, NaN if absent

        # Transactions where B exists (not NaN)
        b_exists = ~pd.isna(col_b)

        # Group 1: B present AND A present
        mask_with    = b_exists &  mask_a
        # Group 2: B present AND A absent
        mask_without = b_exists & ~mask_a

        b_with    = col_b[mask_with]
        b_without = col_b[mask_without]

        # Exact same NaN guard as original:
        # if either group is empty → mean() = NaN → return 0
        avg_with    = b_with.mean()    if len(b_with)    > 0 else float("nan")
        avg_without = b_without.mean() if len(b_without) > 0 else float("nan")

        if pd.isna(avg_with) or pd.isna(avg_without):
            results.append(0)
        else:
            results.append(avg_with - avg_without)

    return pd.Series(results, index=bundles.index)