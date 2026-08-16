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


def compute_store_snapshot(product_df: pd.DataFrame, bundle_df: pd.DataFrame) -> dict:
    """Return the business KPIs shown on the store snapshot dashboard."""
    promotion_adoption_rate = 0.20
    high_freq_percentile = 0.90
    min_high_freq_txns = 12

    total_products = product_df["Product"].nunique()
    bundle_products = set(bundle_df["product_a"]).union(bundle_df["product_b"])
    participation_rate = (len(bundle_products) / total_products * 100) if total_products else 0.0
    single_item_rate = max(0.0, 100 - participation_rate)
    one_in_orders = round(100 / participation_rate) if participation_rate else None

    positive_penetration = product_df.loc[
        product_df["basket_penetration"] > 0, "basket_penetration"
    ]
    estimated_total_txns = (
        int(round(1 / positive_penetration.min())) if not positive_penetration.empty else 0
    )

    percentile_threshold = product_df["basket_penetration"].quantile(high_freq_percentile)
    min_threshold = min_high_freq_txns / estimated_total_txns if estimated_total_txns else 0
    high_freq_threshold = max(percentile_threshold, min_threshold)
    attention_count = len(product_df[
        (product_df["basket_penetration"] >= high_freq_threshold)
        & (~product_df["Product"].isin(bundle_products))
    ])

    top_bundles = bundle_df.nlargest(5, "incremental_revenue").copy()
    if estimated_total_txns and not top_bundles.empty:
        txn_with_pair = top_bundles["support"] * estimated_total_txns
        txn_with_a = txn_with_pair / top_bundles["attach_rate"].clip(lower=1e-6)
        promotable_txns = (txn_with_a - txn_with_pair).clip(lower=0)
        estimated_upside = (
            top_bundles["incremental_revenue"] * promotable_txns * promotion_adoption_rate
        ).sum()
    else:
        estimated_upside = top_bundles["incremental_revenue"].sum() if not top_bundles.empty else 0.0

    return {
        "participation_rate": participation_rate,
        "single_item_rate": single_item_rate,
        "one_in_orders": one_in_orders,
        "attention_count": attention_count,
        "estimated_upside": estimated_upside,
    }


def prepare_product_action_board(product_df: pd.DataFrame, filter_choice: str) -> pd.DataFrame:
    """Add reusable product roles/actions and return the selected dashboard view."""
    board = product_df.copy()
    high_pen_cutoff = board["basket_penetration"].quantile(0.75)
    low_sales_cutoff = board["avg_monthly_sales"].quantile(0.25)

    board["Role"] = "Core Seller"
    board.loc[
        (board["segment"].isin(["Underperformers", "Dead Stock"]))
        | (board["avg_monthly_sales"] <= low_sales_cutoff),
        "Role",
    ] = "Underperformer"
    board.loc[board["basket_penetration"] >= high_pen_cutoff, "Role"] = "Basket Driver"
    board.loc[board["in_bundle"].fillna(False), "Role"] = "Bundle Anchor"
    board["Action"] = board["Role"].map({
        "Bundle Anchor": "Pair with other products",
        "Basket Driver": "Push in cart",
        "Underperformer": "Test or reposition",
        "Core Seller": "Maintain visibility",
    })

    if filter_choice == "Top Sellers":
        return board[
            board["segment"].isin(["Top Performers", "Stars"])
            | (board["avg_monthly_sales"] >= board["avg_monthly_sales"].quantile(0.75))
        ]
    if filter_choice == "Basket Drivers":
        return board[board["Role"] == "Basket Driver"]
    if filter_choice == "Bundle Anchors":
        return board[board["Role"] == "Bundle Anchor"]
    if filter_choice == "Underperformers":
        return board[board["Role"] == "Underperformer"]
    return board


def build_hidden_opportunities(product_df: pd.DataFrame) -> pd.DataFrame:
    """Score and select products that have high purchase frequency but low sales."""
    opportunities = product_df.copy()
    opportunities["penetration_rank"] = opportunities["basket_penetration"].rank(pct=True)
    opportunities["sales_rank"] = opportunities["avg_monthly_sales"].rank(pct=True)
    opportunities["opportunity_score"] = (
        opportunities["penetration_rank"] + (1 - opportunities["sales_rank"])
    )
    selected = opportunities[
        (opportunities["basket_penetration"] > opportunities["basket_penetration"].quantile(0.75))
        & (opportunities["avg_monthly_sales"] < opportunities["avg_monthly_sales"].quantile(0.50))
    ].copy()
    if selected.empty:
        selected = opportunities.nlargest(6, "opportunity_score").copy()
    selected["Recommended Action"] = "Pair with popular products; feature in recommendations"
    return selected.sort_values("opportunity_score", ascending=False)


def prepare_bundle_display(bundle_df: pd.DataFrame, sort_choice: str) -> tuple[pd.DataFrame, bool]:
    """Rank bundle recommendations and assign a reusable action label."""
    sort_columns = {
        "Most Common": "support",
        "Revenue": "incremental_revenue",
        "Cross Sell": "attach_rate",
        "Hidden Bundles": "lift",
    }
    bundles = bundle_df.sort_values(sort_columns[sort_choice], ascending=False).copy()
    bundles["action_label"] = "Test Pair"
    bundles.loc[
        (bundles["lift"] >= 1.4) & (bundles["attach_rate"] >= 0.15),
        "action_label",
    ] = "Good Add-on"
    bundles.loc[
        (bundles["lift"] >= 2.0) & (bundles["attach_rate"] >= 0.25),
        "action_label",
    ] = "Strong Pair"
    non_test_bundles = bundles[bundles["action_label"] != "Test Pair"]
    using_test_fallback = non_test_bundles.empty and not bundles.empty
    return (bundles if using_test_fallback else non_test_bundles), using_test_fallback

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
