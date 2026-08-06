import streamlit as st

def render_bundle_explorer(bundle_df):
    try:
        st.markdown("### 🔗 Bundle Action Board")
        st.markdown("<p style='color: #475569;'>Select a filter below to generate bundles based on your preferred strategy.</p>", unsafe_allow_html=True)

        # Custom CSS for buttons and radio styling
        st.markdown("""
        <style>
        /* Load More button styling */
        div[data-testid="stButton"] button {
            background: #F1F5F9 !important;
            color: #0F172A !important;
            border: 1px solid #E2E8F0 !important;
            border-radius: 999px !important;
            padding: 12px 24px !important;
            font-weight: 600 !important;
            margin-top: 0 !important;
            transition: all 0.2s ease !important;
            box-shadow: 0 1px 3px rgba(0, 0, 0, 0.06) !important;
        }
        div[data-testid="stButton"] button *,
        div[data-testid="stButton"] button p,
        div[data-testid="stButton"] button span {
            color: #0F172A !important;
            fill: #0F172A !important;
        }
        div[data-testid="stButton"] button:hover {
            transform: translateY(-1px) !important;
            background: #E2E8F0 !important;
            box-shadow: 0 4px 12px rgba(0, 0, 0, 0.1) !important;
        }
        
        /* Radio button styling */
        .stRadio > div {
            background: #FFFFFF !important;
            border: 1px solid #E2E8F0 !important;
            border-radius: 12px !important;
            padding: 16px !important;
            margin-bottom: 20px !important;
        }
        .stRadio > div > div > div > div {
            background: #F8FAFC !important;
            color: #0F172A !important;
            border: 1px solid #E2E8F0 !important;
            border-radius: 999px !important;
            padding: 8px 16px !important;
            margin: 4px !important;
            transition: all 0.2s ease !important;
        }
        .stRadio > div > div > div > div:hover {
            background: #E2E8F0 !important;
            border-color: #CBD5E1 !important;
            color: #0F172A !important;
        }
        .stRadio > div > div > div > div[data-checked="true"] {
            background: #E2E8F0 !important;
            color: #0F172A !important;
            border-color: #CBD5E1 !important;
        }
        
        /* Dropdown styling */
        div[data-testid="stSelectbox"] > div > div > div {
            background: #FFFFFF !important;
            border: 1px solid #E2E8F0 !important;
            border-radius: 10px !important;
            color: #0F172A !important;
        }
        div[data-testid="stSelectbox"] > div > div > div:hover {
            border-color: #CBD5E1 !important;
        }
        </style>
        """, unsafe_allow_html=True)

        if "show_bundle_recommended_actions" not in st.session_state:
            st.session_state.show_bundle_recommended_actions = False

        # Controls row: bundle filters (left) + Recommended Actions button (far right)
        controls_left, controls_right = st.columns([5.0, 2.0])

        with controls_left:
            bundle_sort = st.radio(
                "Bundle Filters",
                ["Revenue", "Cross Sell", "Hidden Bundles", "Most Common"],
                index=0,
                horizontal=True,
                label_visibility="collapsed"
            )

        with controls_right:
            st.markdown("<div style='height:4px;'></div>", unsafe_allow_html=True)
            action_btn_label = (
                "Hide Recommended Actions"
                if st.session_state.show_bundle_recommended_actions
                else "Show Recommended Actions"
            )
            if st.button(action_btn_label, key="toggle_bundle_recommended_actions", width="stretch"):
                st.session_state.show_bundle_recommended_actions = (
                    not st.session_state.show_bundle_recommended_actions
                )
                st.rerun()

        # Sorting Logic
        if bundle_sort == "Most Common":
            bundle_view = bundle_df.sort_values("support", ascending=False)
        elif bundle_sort == "Revenue":
            bundle_view = bundle_df.sort_values("incremental_revenue", ascending=False)
        elif bundle_sort == "Cross Sell":
            bundle_view = bundle_df.sort_values("attach_rate", ascending=False)
        else: # Hidden Bundles
            bundle_view = bundle_df.sort_values("lift", ascending=False)

        def get_action(row):
            if row["lift"] >= 2.0 and row["attach_rate"] >= 0.25:
                return "Strong Pair"
            if row["lift"] >= 1.4 and row["attach_rate"] >= 0.15:
                return "Good Add-on"
            return "Test Pair"

        # Prefer strong/add-on actions; if none exist for this filter, fall back to test actions.
        bundle_view = bundle_view.copy()
        bundle_view["action_label"] = bundle_view.apply(get_action, axis=1)
        non_test_view = bundle_view[bundle_view["action_label"] != "Test Pair"]
        using_test_fallback = non_test_view.empty and not bundle_view.empty
        display_view = bundle_view if using_test_fallback else non_test_view

        if 'bundle_limit' not in st.session_state:
            st.session_state.bundle_limit = 6

        cards = display_view.head(st.session_state.bundle_limit).to_dict("records")

        if st.session_state.show_bundle_recommended_actions:
            recommendation_rows = display_view.head(3).to_dict("records")
            if recommendation_rows:
                actions_html = ""
                for rec in recommendation_rows:
                    rec_action = rec["action_label"]
                    actions_html += (
                        f"<li style='margin:0 0 8px 0;'>"
                        f"Add <strong>{rec['product_a']} + {rec['product_b']}</strong> as "
                        f"<strong>{rec_action}</strong> "
                        f"(appears together in <strong>{rec['attach_rate'] * 100:.1f}%</strong> of orders, "
                        f"est. monthly upside <strong>${rec['incremental_revenue']:.2f}</strong>)."
                        f"</li>"
                    )

                st.html(
                    f"""
                    <div style="background:#FFFBEB; border:1px solid #FDE68A; border-radius:14px; padding:16px 18px; margin:10px 0 20px 0;">
                        {"<p style='margin:0 0 8px 0; color:#92400E; font-size:13px;'><strong>Fallback active:</strong> showing Test Pair bundles because no Strong Pair or Good Add-on bundles were available for this filter.</p>" if using_test_fallback else ""}
                        <ul style="margin:0; padding-left:18px; color:#78350F; font-size:14px;">{actions_html}</ul>
                    </div>
                    """
                )
            else:
                st.html(
                    """
                    <div style="background:#FFFBEB; border:1px solid #FDE68A; border-radius:14px; padding:16px 18px; margin:10px 0 20px 0;">
                        <h4 style="margin:0 0 6px 0; color:#92400E;">Recommended Actions</h4>
                        <p style="margin:0; color:#78350F; font-size:13px;">No bundles available to recommend for the current filter.</p>
                    </div>
                    """
                )

        for i in range(0, len(cards), 2):
            cols = st.columns(2)
            for col, row in zip(cols, cards[i:i+2]):
                with col:
                    action = row["action_label"]

                    html_content = f"""
                    <div style="background:#FFFFFF; border:1px solid #E2E8F0; padding:20px; border-radius:14px; margin-bottom:20px; box-shadow: 0 1px 3px rgba(0, 0, 0, 0.06);">
                        <h4 style="color:#0F172A; margin:0;">{row['product_a']} + {row['product_b']}</h4>
                        <p style="color:#475569; font-size:12px; font-weight:600; text-transform:uppercase; margin-bottom:15px;">{row['bundle_type']}</p>

                        <div style="background:#D1FAE5; border:1px solid #A7F3D0; padding:12px; border-radius:10px; margin-bottom:15px;">
                            <span style="color:#065F46; font-size:13px;">Est. Monthly Upside</span>
                            <h3 style="color:#065F46; margin:0;">${row['incremental_revenue']:.2f}</h3>
                        </div>

                        <p style="margin:5px 0; font-size:14px; color:#475569;">🤝 <b>Appears together in orders:</b> {row['attach_rate']*100:.1f}%</p>
                        <p style="margin:5px 0; font-size:14px; color:#475569;">📈 <b>Co-purchase consistency:</b> {row['lift']:.2f}x more likely than usual</p>
                        <p style="margin:5px 0; font-size:14px; color:#475569;">✅ <b>Action:</b> {action}</p>
                    </div>
                    """
                    st.html(html_content)

        if st.session_state.bundle_limit < len(display_view):
            # Center the Load More button using columns
            col_left, col_center, col_right = st.columns([1, 2, 1])
            with col_center:
                if st.button("🔄 Load More Bundles", key="load_more_bundles", width="stretch"):
                    st.session_state.bundle_limit += 6
                    st.rerun()

        if using_test_fallback:
            st.info("Showing Test Pair bundles because no Strong Pair or Good Add-on bundles were found for this filter.")
        elif display_view.empty:
            st.info("No bundle actions available for the selected filter.")

    except KeyError as e:
        st.error(f"❌ Missing required column in bundle data: {str(e)}")
        st.error("Please ensure your data contains the necessary bundle metrics.")
    except Exception as e:
        st.error(f"❌ Error displaying bundle explorer: {str(e)}")
        st.error("Please try refreshing the page or re-uploading your data.")
