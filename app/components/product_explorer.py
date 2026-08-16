import streamlit as st
from metrics.metrics import prepare_product_action_board

def render_product_explorer(product_df, bundle_df):
    try:
        # Custom CSS for consistent styling
        st.markdown("""
        <style>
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
        
        /* Text input styling */
        div[data-testid="stTextInput"] input {
            background: #FFFFFF !important;
            border: 1px solid #CBD5E1 !important;
            color: #0F172A !important;
            border-radius: 8px !important;
        }
        div[data-testid="stTextInput"] input:focus {
            border-color: #CBD5E1 !important;
            background: #FFFFFF !important;
            box-shadow: 0 0 0 3px rgba(203, 213, 225, 0.1) !important;
        }
        
        /* Dropdown (selectbox) styling */
        div[data-testid="stSelectbox"] > div > div > div {
            background: #FFFFFF !important;
            border: 1px solid #E2E8F0 !important;
            border-radius: 8px !important;
            color: #0F172A !important;
        }
        div[data-testid="stSelectbox"] > div > div > div:hover {
            border-color: #CBD5E1 !important;
        }
        </style>
        """, unsafe_allow_html=True)
        # Use sub-tabs to prevent scrolling
        sub_tab1, sub_tab2 = st.tabs(["📋 Main Action Board", "🔍 Partner Search & Drill-Down"])

        with sub_tab1:
            st.markdown("### 📦 Product Action Board")
            # Your existing filtering logic...
            filter_choice = st.radio(
                "Action Filters",
                ["Top Sellers", "Basket Drivers", "Bundle Anchors", "Underperformers"],
                horizontal=True, label_visibility="collapsed"
            )

            df = prepare_product_action_board(product_df, filter_choice)

            # Decision-ready table with explicit role-action mapping.
            display_df = df[["Product", "Role", "Action", "avg_monthly_sales", "basket_penetration", "demand_behavior"]]

            # Suggested Action Logic and Dataframe display
            st.dataframe(display_df.sort_values("avg_monthly_sales", ascending=False),
                column_config={
                    "avg_monthly_sales": st.column_config.NumberColumn("Average Monthly Sales", format="$%.2f"),
                    "basket_penetration": st.column_config.ProgressColumn("Purchase Rate (%)", format="%.2f", min_value=0, max_value=1),
                },
                hide_index=True, width="stretch"
            )

        with sub_tab2:
            st.markdown("### 🔍 Bundle Partner Search")

            # Create two columns for search options
            col1, col2 = st.columns(2)

            with col1:
                search_query = st.text_input("Type product name...", placeholder="e.g. Milk", key="search_input")

            with col2:
                all_products = sorted(product_df["Product"].tolist())
                selected_product = st.selectbox("Or select from dropdown", [""] + all_products, key="product_dropdown")

            # Determine which product to use
            product_selected = None
            if search_query:
                # Filter product list based on search
                matches = product_df[product_df["Product"].str.contains(search_query, case=False)]["Product"].tolist()
                if matches:
                    if len(matches) == 1:
                        product_selected = matches[0]
                    else:
                        product_selected = st.selectbox("Select exact product", matches, key="match_selectbox")
                else:
                    st.warning("No products found matching that name.")
            elif selected_product and selected_product != "":
                product_selected = selected_product

            if product_selected:
                related_bundles = bundle_df[(bundle_df["product_a"] == product_selected) | (bundle_df["product_b"] == product_selected)]
                if not related_bundles.empty:
                    st.dataframe(
                        related_bundles[["product_a", "product_b", "attach_rate", "incremental_revenue"]].rename(columns={"attach_rate": "Appears Together (%)", "incremental_revenue": "Est. Monthly Upside"}),
                        column_config={"Est. Monthly Upside": st.column_config.NumberColumn(format="$%.2f")},
                        hide_index=True, width="stretch"
                    )
                else:
                    st.info("No bundle relationships found for this product.")

    except KeyError as e:
        st.error(f"❌ Missing required column in product data: {str(e)}")
        st.error("Please ensure your data contains the necessary product metrics.")
    except Exception as e:
        st.error(f"❌ Error displaying product explorer: {str(e)}")
        st.error("Please try refreshing the page or re-uploading your data.")
