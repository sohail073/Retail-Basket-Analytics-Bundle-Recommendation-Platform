# =============================================================================
# main.py — Pipeline Orchestrator
# Extracted from Section 6 of bundle_engine_v2.ipynb
#
# Wires all modules together in the correct dependency order:
#   data_cleaning → product_engine → bundle_engine → final output
#
# Usage:
#   python main.py
#   python main.py --data path/to/your/file.csv
#   python main.py --data path/to/your/file.csv --output ./results
# =============================================================================

import argparse
from pathlib import Path

from cleaning.data_cleaning import load_and_clean
from engines.product_engine import (
    build_product_base,
    build_product_behavior,
    build_product_action_table,
)
from engines.bundle_engine import (
    prune_candidates,
    build_association_rules,
    build_bundle_candidates,
    enrich_bundles,
    build_bundle_action_table,
)
from config import DATA_PATH


# =============================================================================
# Pipeline
# =============================================================================

def run_pipeline(data_path: str, output_dir: str = "output") -> dict:
    """
    Run the full bundle engine pipeline end-to-end.

    Parameters
    ----------
    data_path : str
        Path to the raw retail CSV file.
    output_dir : str, optional
        Directory to save CSVs. Defaults to 'output/' in the project root.
        Created automatically if it doesn't exist.

    Returns
    -------
    dict with keys:
        'product_action_table' : pd.DataFrame
        'bundle_action_table'  : pd.DataFrame
        'product_output_path'  : str
        'bundle_output_path'   : str
    """

    # -------------------------------------------------------------------------
    # Step 1 — Data Cleaning
    # -------------------------------------------------------------------------
    print("[1/6] Loading and cleaning data...")
    df_clean = load_and_clean(data_path)
    print(f"      df_clean shape: {df_clean.shape}")

    # -------------------------------------------------------------------------
    # Step 2 — Product Core Metrics
    # -------------------------------------------------------------------------
    print("[2/6] Building product base (revenue, frequency, segments)...")
    product_base = build_product_base(df_clean)
    print(f"      product_base shape: {product_base.shape}")

    # -------------------------------------------------------------------------
    # Step 3 — Product Stability Metrics
    # -------------------------------------------------------------------------
    print("[3/6] Building product behavior (demand & price stability)...")
    product_behavior = build_product_behavior(df_clean, product_base)
    print(f"      product_behavior shape: {product_behavior.shape}")

    # -------------------------------------------------------------------------
    # Step 4 — Product Operational Engine
    # -------------------------------------------------------------------------
    print("[4/6] Building product action table (stock, reorder, pricing)...")
    product_action_table = build_product_action_table(df_clean, product_behavior)
    print(f"      product_action_table shape: {product_action_table.shape}")

    # -------------------------------------------------------------------------
    # Step 5 — Bundle Engine
    # -------------------------------------------------------------------------
    print("[5/6] Running bundle engine (Apriori + incremental revenue)...")

    df_filtered      = prune_candidates(df_clean)
    rules            = build_association_rules(df_filtered)

    # Demo-sized datasets can be too sparse for the default pruning threshold.
    # Retry once with a lower cutoff before giving up.
    if rules.empty:
        print("      No bundle rules at default pruning threshold; retrying with a lower cutoff...")
        df_filtered = prune_candidates(df_clean, min_txn=20)
        rules = build_association_rules(df_filtered)
    unique_bundles   = build_bundle_candidates(rules)
    unique_bundles   = enrich_bundles(unique_bundles, df_clean)

    bundle_action_table, product_action_table = build_bundle_action_table(
        unique_bundles,
        product_behavior,
        product_action_table,
    )
    print(f"      bundle_action_table shape (before filter): {bundle_action_table.shape}")

    # -------------------------------------------------------------------------
    # Step 6 — Final Output Layer (Section 6)
    # -------------------------------------------------------------------------
    print("[6/6] Finalizing output tables...")

    # Clean product action table — sort by avg_monthly_sales descending
    product_action_table = product_action_table.sort_values(
        by="avg_monthly_sales", ascending=False
    ).reset_index(drop=True)

    # Clean bundle action table — sort by score (strength) then revenue,
    # filter out weak/negative bundles
    bundle_action_table = (
        bundle_action_table
        .sort_values(by=["score", "incremental_revenue"], ascending=False)
        .reset_index(drop=True)
    )
    bundle_action_table = bundle_action_table[
        (bundle_action_table["incremental_revenue"] > 0) &
        (bundle_action_table["bundle_type"] != "Weak Bundle")
    ]

    print(f"      product_action_table final shape: {product_action_table.shape}")
    print(f"      bundle_action_table  final shape: {bundle_action_table.shape}")

    # -------------------------------------------------------------------------
    # Save to output/ directory
    # -------------------------------------------------------------------------
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    product_path = output_dir / "product_action_table.csv"
    bundle_path  = output_dir / "bundle_action_table.csv"

    product_action_table.to_csv(product_path, index=False)
    bundle_action_table.to_csv(bundle_path, index=False)

    print(f"\n      Saved -> {product_path}")
    print(f"      Saved -> {bundle_path}")

    print("\nPipeline complete.")

    return {
        "product_action_table": product_action_table,
        "bundle_action_table":  bundle_action_table,
        "product_output_path": str(product_path),
        "bundle_output_path": str(bundle_path),
    }


# =============================================================================
# CLI Entry Point
# =============================================================================

def parse_args():
    parser = argparse.ArgumentParser(
        description="Run the Bundle Engine pipeline."
    )
    parser.add_argument(
        "--data",
        type=str,
        default=DATA_PATH,
        help="Path to raw retail CSV (default: DATA_PATH from config.py)",
    )
    parser.add_argument(
        "--output",
        type=str,
        default="output",
        help="Directory to save output CSVs (default: ./output)",
    )
    return parser.parse_args()


if __name__ == "__main__":
    args = parse_args()
    results = run_pipeline(data_path=args.data, output_dir=args.output)

    print("\n--- Product Action Table (top 5) ---")
    print(results["product_action_table"].head().to_string())

    print("\n--- Bundle Action Table (top 5) ---")
    print(results["bundle_action_table"].head().to_string())
