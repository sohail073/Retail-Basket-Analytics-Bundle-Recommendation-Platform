import streamlit as st
from metrics.metrics import compute_store_snapshot

def render_store_snapshot(product_df, bundle_df):
    try:
        snapshot = compute_store_snapshot(product_df, bundle_df)
        estimated_upside = (
            f"${snapshot['estimated_upside']/1000:.1f}k"
            if snapshot["estimated_upside"] >= 1000
            else f"${snapshot['estimated_upside']:.2f}"
        )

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
                f"Single-item: {snapshot['single_item_rate']:.1f}% | 1 in {snapshot['one_in_orders']} orders includes a bundle"
                if snapshot["one_in_orders"] is not None
                else f"Single-item: {snapshot['single_item_rate']:.1f}% | No bundle orders yet"
            )
            st.html(
                f"""
                <div class="snapshot-kpi-card">
                    <p class="snapshot-kpi-label">🔄 Bundle Participation</p>
                    <p class="snapshot-kpi-value">{snapshot['participation_rate']:.1f}%</p>
                    <p class="snapshot-kpi-subtitle">{participation_subtitle}</p>
                </div>
                """
            )
        with col2:
            st.html(
                f"""
                <div class="snapshot-kpi-card">
                    <p class="snapshot-kpi-label">🎯 Products Needing Attention</p>
                    <p class="snapshot-kpi-value">{snapshot['attention_count']}</p>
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
