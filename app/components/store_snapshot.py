import streamlit as st

def render_store_snapshot(product_df, bundle_df):
    try:
        PROMOTION_ADOPTION_RATE = 0.20
        HIGH_FREQ_PERCENTILE = 0.90
        MIN_HIGH_FREQ_TXNS = 12

        # Logic Calculations
        total_products = product_df["Product"].nunique()
        bundle_products = set(bundle_df["product_a"]).union(set(bundle_df["product_b"]))
        participation_rate = (len(bundle_products) / total_products * 100) if total_products > 0 else 0
        single_item_rate = max(0.0, 100 - participation_rate)
        one_in_orders = round(100 / participation_rate) if participation_rate > 0 else None

        # Estimate total transactions from smallest positive basket penetration (often 1 / total_txns).
        positive_pen = product_df.loc[product_df["basket_penetration"] > 0, "basket_penetration"]
        if positive_pen.empty:
            estimated_total_txns = 0
        else:
            min_pen = positive_pen.min()
            estimated_total_txns = int(round(1 / min_pen)) if min_pen > 0 else 0

        # Thresholded high-frequency definition to avoid long-tail noise.
        percentile_pen_threshold = product_df["basket_penetration"].quantile(HIGH_FREQ_PERCENTILE)
        if estimated_total_txns > 0:
            min_pen_threshold = MIN_HIGH_FREQ_TXNS / estimated_total_txns
            high_freq_threshold = max(percentile_pen_threshold, min_pen_threshold)
        else:
            high_freq_threshold = percentile_pen_threshold

        products_needing_attention = product_df[
            (product_df["basket_penetration"] >= high_freq_threshold)
            & (~product_df["Product"].isin(bundle_products))
        ]
        attention_count = len(products_needing_attention)

        # Calculate exposure-adjusted Estimated Monthly Upside from top 5 revenue bundles.
        top5_bundles = bundle_df.sort_values("incremental_revenue", ascending=False).head(5).copy()
        if estimated_total_txns > 0 and not top5_bundles.empty:
            top5_bundles["txn_with_pair"] = top5_bundles["support"] * estimated_total_txns
            top5_bundles["txn_with_a"] = top5_bundles["txn_with_pair"] / top5_bundles["attach_rate"].clip(lower=1e-6)
            top5_bundles["promotable_txn"] = (top5_bundles["txn_with_a"] - top5_bundles["txn_with_pair"]).clip(lower=0)
            top5_bundles["estimated_pair_upside"] = (
                top5_bundles["incremental_revenue"] *
                top5_bundles["promotable_txn"] *
                PROMOTION_ADOPTION_RATE
            )
            top5_revenue = top5_bundles["estimated_pair_upside"].sum()
        else:
            # Safe fallback when transaction exposure cannot be inferred.
            top5_revenue = top5_bundles["incremental_revenue"].sum() if not top5_bundles.empty else 0

        # Format as currency with "k" suffix if >= 1000
        if top5_revenue >= 1000:
            revenue_formatted = f"${top5_revenue/1000:.1f}k"
        else:
            revenue_formatted = f"${top5_revenue:.2f}"
        estimated_upside = revenue_formatted

        # Render KPI cards
        st.markdown(
            """
            <style>
            .snapshot-kpi-card {
                background: #FFFFFF;
                border: 1px solid #E2E8F0;
                border-radius: 14px;
                padding: 18px;
                box-shadow: 0 1px 3px rgba(0, 0, 0, 0.06);
                min-height: 122px;
            }
            .snapshot-kpi-label {
                color: #475569;
                font-size: 13px;
                font-weight: 600;
                margin: 0 0 8px 0;
            }
            .snapshot-kpi-value {
                color: #0F172A;
                font-size: 30px;
                font-weight: 800;
                line-height: 1.15;
                margin: 0;
            }
            .snapshot-kpi-subtitle {
                color: #64748B;
                font-size: 12px;
                line-height: 1.35;
                margin: 8px 0 0 0;
            }
            </style>
            """,
            unsafe_allow_html=True,
        )

        col1, col2, col3 = st.columns(3)

        with col1:
            participation_subtitle = (
                f"Single-item: {single_item_rate:.1f}% | 1 in {one_in_orders} orders includes a bundle"
                if one_in_orders is not None
                else f"Single-item: {single_item_rate:.1f}% | No bundle orders yet"
            )
            st.html(
                f"""
                <div class="snapshot-kpi-card">
                    <p class="snapshot-kpi-label">🔄 Bundle Participation</p>
                    <p class="snapshot-kpi-value">{participation_rate:.1f}%</p>
                    <p class="snapshot-kpi-subtitle">{participation_subtitle}</p>
                </div>
                """
            )
        with col2:
            st.html(
                f"""
                <div class="snapshot-kpi-card">
                    <p class="snapshot-kpi-label">🎯 Products Needing Attention</p>
                    <p class="snapshot-kpi-value">{attention_count}</p>
                    <p class="snapshot-kpi-subtitle">High-frequency products with no bundle promotion</p>
                </div>
                """
            )
        with col3:
            st.html(
                f"""
                <div class="snapshot-kpi-card">
                    <p class="snapshot-kpi-label">📊 Estimated Monthly Upside</p>
                    <p class="snapshot-kpi-value">{estimated_upside}</p>
                    <p class="snapshot-kpi-subtitle">If top 5 bundle pairs were actively promoted (20% adoption assumption)</p>
                </div>
                """
            )

    except KeyError as e:
        st.error(f"❌ Missing required column in data: {str(e)}")
        st.error("Please ensure your data contains the necessary metrics.")
    except Exception as e:
        st.error(f"❌ Error displaying store snapshot: {str(e)}")
        st.error("Please try refreshing the page or re-uploading your data.")