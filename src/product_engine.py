# =============================================================================
# product_engine.py — Product Core, Stability & Operational Engine
# Extracted from Sections 2, 3, and 4 of bundle_engine_v2.ipynb
#
# Input  : df_clean (from data_cleaning.py)
# Output : product_action_table, product_behavior
# =============================================================================

import pandas as pd

from config import (
    SEGMENT_HIGH_PERCENTILE,
    STOCK_MULTIPLIER,
    LEAD_TIME_DAYS,
    DAYS_IN_MONTH,
    MIN_REORDER_POINT,
    LOW_VOLUME_MONTH_THRESHOLD,
    LOW_VOLUME_MEAN_QTY_PERCENTILE,
    LOW_VOLUME_CV_STEADY,
    LOW_VOLUME_CV_SPIKY,
)
# (Dynamic binning removed dependency on metrics.py functions)


# =============================================================================
# Section 2 — Product Core Metrics
# =============================================================================

def build_product_base(df_clean: pd.DataFrame) -> pd.DataFrame:
    """
    Compute total revenue, transaction frequency, percentile ranks,
    and segment classification per product.

    Segments:
        Stars      : rev_pct >= threshold AND freq_pct >= threshold
        Staples    : rev_pct <  threshold AND freq_pct >= threshold
        Niche      : rev_pct >= threshold AND freq_pct <  threshold
        Dead Stock : both below threshold

    Parameters
    ----------
    df_clean : pd.DataFrame
        Cleaned transaction DataFrame from data_cleaning.py.

    Returns
    -------
    pd.DataFrame
        product_base with columns:
        Product, total_revenue, frequency, rev_pct, freq_pct, segment
    """
    # Total revenue per product
    product_revenue = (
        df_clean.groupby("Product")["revenue"]
        .sum()
        .reset_index(name="total_revenue")
    )

    # Transaction frequency per product
    product_frequency = (
        df_clean.groupby("Product")["Transaction_ID"]
        .nunique()
        .reset_index(name="frequency")
    )

    # Merge core metrics
    product_base = product_revenue.merge(
        product_frequency,
        on="Product",
        how="inner"
    )

    # Percentile ranks
    product_base["rev_pct"]  = product_base["total_revenue"].rank(pct=True)
    product_base["freq_pct"] = product_base["frequency"].rank(pct=True)

    # Segmentation
    product_base["segment"] = product_base.apply(_segment_product, axis=1)

    return product_base


def _segment_product(row: pd.Series) -> str:
    """Classify a product row into a segment based on percentile thresholds."""
    high = SEGMENT_HIGH_PERCENTILE
    if row["rev_pct"] >= high and row["freq_pct"] >= high:
        return "Top Performers"
    elif row["rev_pct"] < high and row["freq_pct"] >= high:
        return "Reliable Sellers"
    elif row["rev_pct"] >= high and row["freq_pct"] < high:
        return "High-Margin Specialty"
    else:
        return "Underperformers"


# =============================================================================
# Section 3 — Product Stability Metrics
# =============================================================================

def build_product_behavior(df_clean: pd.DataFrame, product_base: pd.DataFrame) -> pd.DataFrame:
    """
    Extend product_base with demand and price stability metrics.

    Metrics added:
        demand_cv       : CV of monthly quantity sold
        price_cv        : CV of unit price
        mean_price      : mean unit price
        std_price       : std of unit price
        price_points    : number of unique price points
        demand_behavior : Stable / Fluctuating / Spiky
        price_behavior  : Stable Price / Moderate Price Change / Volatile Price

    Parameters
    ----------
    df_clean : pd.DataFrame
        Cleaned transaction DataFrame from data_cleaning.py.
    product_base : pd.DataFrame
        Output of build_product_base().

    Returns
    -------
    pd.DataFrame
        product_behavior — product_base extended with stability columns.
    """
    # Monthly sales per product
    monthly_sales = (
        df_clean.groupby(["Product", "year_month"])["Quantity"]
        .sum()
        .reset_index()
    )

    # Demand stability (CV + low-volume diagnostics)
    demand_stability = (
        monthly_sales.groupby("Product")["Quantity"]
        .agg(["mean", "std", "count", "max", "median"])
        .reset_index()
    )
    demand_stability = demand_stability.rename(columns={
        "mean": "mean_monthly_qty",
        "std": "std_monthly_qty",
        "count": "active_months",
        "max": "max_monthly_qty",
        "median": "median_monthly_qty",
    })
    demand_stability["demand_cv"] = (
        demand_stability["std_monthly_qty"] / demand_stability["mean_monthly_qty"]
    )
    demand_stability["spike_ratio"] = (
        demand_stability["max_monthly_qty"] /
        demand_stability["median_monthly_qty"].replace(0, pd.NA)
    )

    # Price stability (CV)
    price_stability = (
        df_clean.groupby("Product")["UnitPrice"]
        .agg(["mean", "std", "nunique"])
        .reset_index()
    )
    price_stability["price_cv"] = (
        price_stability["std"] / price_stability["mean"]
    )
    price_stability = price_stability.rename(columns={
        "mean":   "mean_price",
        "std":    "std_price",
        "nunique": "price_points"
    })

    # Merge stability into product_base
    product_behavior = product_base.merge(
        demand_stability, on="Product", how="left"
    )
    product_behavior = product_behavior.merge(
        price_stability[["Product", "mean_price", "std_price", "price_cv", "price_points"]],
        on="Product",
        how="left"
    )

    # Dynamic demand classification (Terciles for valid CV values)
    valid_demand = product_behavior["demand_cv"].notna()
    demand_rank = product_behavior.loc[valid_demand, "demand_cv"].rank(pct=True)
    product_behavior.loc[demand_rank.index[demand_rank <= 0.333], "demand_behavior"] = "Stable Demand"
    product_behavior.loc[
        demand_rank.index[(demand_rank > 0.333) & (demand_rank <= 0.666)],
        "demand_behavior",
    ] = "Fluctuating Demand"
    product_behavior.loc[demand_rank.index[demand_rank > 0.666], "demand_behavior"] = "Spiky Demand"

    # Fallback for sparse histories: classify low-volume products instead of Unknown.
    low_volume_cutoff = product_behavior["mean_monthly_qty"].quantile(
        LOW_VOLUME_MEAN_QTY_PERCENTILE
    )
    low_volume_mask = (
        (product_behavior["active_months"] <= LOW_VOLUME_MONTH_THRESHOLD)
        | (product_behavior["mean_monthly_qty"] <= low_volume_cutoff)
    )
    demand_missing = product_behavior["demand_behavior"].isna()
    low_volume_missing = demand_missing & low_volume_mask

    low_volume_cv = product_behavior.loc[low_volume_missing, "demand_cv"]
    low_volume_spike = product_behavior.loc[low_volume_missing, "spike_ratio"]
    product_behavior.loc[
        low_volume_missing
        & ((low_volume_cv >= LOW_VOLUME_CV_SPIKY) | (low_volume_spike >= 3.0)),
        "demand_behavior",
    ] = "Spiky Low Volume"
    product_behavior.loc[
        low_volume_missing
        & product_behavior["demand_behavior"].isna()
        & (low_volume_cv >= LOW_VOLUME_CV_STEADY),
        "demand_behavior",
    ] = "Variable Low Volume"
    product_behavior.loc[
        low_volume_missing & product_behavior["demand_behavior"].isna(),
        "demand_behavior",
    ] = "Steady Low Volume"

    # Final non-null guard for any remaining edge cases.
    product_behavior["demand_behavior"] = product_behavior["demand_behavior"].fillna(
        "Variable Low Volume"
    )

    # Dynamic price classification (Terciles for valid CV values)
    valid_price = product_behavior["price_cv"].notna()
    price_rank = product_behavior.loc[valid_price, "price_cv"].rank(pct=True)
    product_behavior.loc[price_rank.index[price_rank <= 0.333], "price_behavior"] = "Stable Price"
    product_behavior.loc[
        price_rank.index[(price_rank > 0.333) & (price_rank <= 0.666)],
        "price_behavior",
    ] = "Moderate Price Change"
    product_behavior.loc[price_rank.index[price_rank > 0.666], "price_behavior"] = "Volatile Price"

    # Sparse price history fallback: one observed price point is treated as stable.
    product_behavior.loc[
        product_behavior["price_behavior"].isna() & (product_behavior["price_points"] <= 1),
        "price_behavior",
    ] = "Stable Price"
    product_behavior["price_behavior"] = product_behavior["price_behavior"].fillna(
        "Moderate Price Change"
    )

    return product_behavior


# =============================================================================
# Section 4 — Product Operational Engine
# =============================================================================

def build_product_action_table(
    df_clean: pd.DataFrame,
    product_behavior: pd.DataFrame
) -> pd.DataFrame:
    """
    Translate product analytics into operational actions.

    Metrics added:
        avg_monthly_sales  : mean monthly quantity sold
        stock_multiplier   : demand-behavior-based multiplier
        recommended_stock  : avg_monthly_sales * stock_multiplier
        daily_sales        : avg_monthly_sales / DAYS_IN_MONTH
        reorder_point      : daily_sales * LEAD_TIME_DAYS (min = MIN_REORDER_POINT)
        price_lower        : mean_price - std_price
        price_upper        : mean_price + std_price
        target_price_range : formatted string "lower – upper"
        basket_penetration : fraction of all transactions containing this product

    Parameters
    ----------
    df_clean : pd.DataFrame
        Cleaned transaction DataFrame from data_cleaning.py.
    product_behavior : pd.DataFrame
        Output of build_product_behavior().

    Returns
    -------
    pd.DataFrame
        product_action_table with final operational columns.
    """
    # Average monthly sales
    monthly_sales = (
        df_clean.groupby(["Product", "year_month"])["Quantity"]
        .sum()
        .reset_index()
    )
    avg_monthly_sales = (
        monthly_sales.groupby("Product")["Quantity"]
        .mean()
        .reset_index(name="avg_monthly_sales")
    )

    product_ops = product_behavior.merge(
        avg_monthly_sales, on="Product", how="left"
    )

    # Recommended stock
    product_ops["stock_multiplier"] = (
        product_ops["demand_behavior"].map(STOCK_MULTIPLIER).fillna(1.0)
    )
    product_ops["recommended_stock"] = (
        product_ops["avg_monthly_sales"] * product_ops["stock_multiplier"]
    ).round(0)

    # Reorder point
    product_ops["daily_sales"] = product_ops["avg_monthly_sales"] / DAYS_IN_MONTH
    product_ops["reorder_point"] = (
        product_ops["daily_sales"] * LEAD_TIME_DAYS
    ).round(0).clip(lower=MIN_REORDER_POINT)

    # Target price range
    product_ops["std_price"] = product_ops["std_price"].fillna(0)
    product_ops["price_lower"] = (
        product_ops["mean_price"] - product_ops["std_price"]
    ).round(2)
    product_ops["price_upper"] = (
        product_ops["mean_price"] + product_ops["std_price"]
    ).round(2)
    product_ops["target_price_range"] = (
        product_ops["price_lower"].astype(str)
        + " – "
        + product_ops["price_upper"].astype(str)
    )

    # Basket penetration
    total_txns = df_clean["Transaction_ID"].nunique()
    txn_with_product = (
        df_clean.groupby("Product")["Transaction_ID"]
        .nunique()
        .reset_index(name="txn_count")
    )
    txn_with_product["basket_penetration"] = (
        txn_with_product["txn_count"] / total_txns
    )
    product_ops = product_ops.merge(
        txn_with_product[["Product", "basket_penetration"]],
        on="Product",
        how="left"
    )

    # Final action table
    product_action_table = product_ops[[
        "Product",
        "segment",
        "avg_monthly_sales",
        "recommended_stock",
        "reorder_point",
        "target_price_range",
        "basket_penetration",
    ]].copy()

    return product_action_table
