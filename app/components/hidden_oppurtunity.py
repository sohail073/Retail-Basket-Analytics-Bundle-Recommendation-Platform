import streamlit as st
import plotly.express as px

def render_hidden_opportunity(product_df):
    try:
        # Split the view into two clear sub-sections
        sub_tab1, sub_tab2 = st.tabs(["🎯 Opportunity Matrix (Visual)", "📈 Priority Action List (Table)"])

        with sub_tab1:
            st.markdown("### ✨ Hidden Opportunity Matrix")
            st.markdown("<p style='color: #475569;'>Target Zone: High Frequency, Low Volume</p>", unsafe_allow_html=True)
            # Your Plotly Scatter Plot code...
            fig = px.scatter(
                product_df, x="avg_monthly_sales", y="basket_penetration", color="segment",
                hover_data=["Product"],
                labels={"avg_monthly_sales": "Average Monthly Sales ($)", "basket_penetration": "Purchase Rate (%)"}
            )

            fig.update_layout(
                paper_bgcolor="rgba(0,0,0,0)",
                plot_bgcolor="#FFFFFF",
                font=dict(color="#0F172A"),
                legend=dict(
                    bgcolor="#F8FAFC",
                    bordercolor="#E2E8F0",
                    borderwidth=1,
                    font=dict(color="#000000"),
                    title=dict(font=dict(color="#000000"))
                ),
                xaxis=dict(
                    gridcolor="#E2E8F0",
                    zerolinecolor="#E2E8F0",
                    tickfont=dict(color="#000000"),
                    title=dict(font=dict(color="#000000"))
                ),
                yaxis=dict(
                    gridcolor="#E2E8F0",
                    zerolinecolor="#E2E8F0",
                    tickfont=dict(color="#000000"),
                    title=dict(font=dict(color="#000000"))
                )
            )

            # Matrix Zone Box
            fig.add_shape(type="rect", xref="paper", yref="paper", x0=0, y0=0.6, x1=0.3, y1=1,
                          fillcolor="rgba(219, 234, 254, 0.3)", line=dict(color="#1E40AF", width=2, dash="dash"))

            # ADDING THE MISSING TEXT LABEL HERE
            fig.add_annotation(
                x=0.15, y=0.9, xref="paper", yref="paper",
                text="Target Zone: High Freq, Low Vol",
                showarrow=False,
                font=dict(color="#1E40AF", size=14)
            )

            st.plotly_chart(fig, width="stretch")

        with sub_tab2:
            st.markdown("### 📈 Priority Opportunity Actions")

            opportunities = product_df.copy()
            opportunities["penetration_rank"] = opportunities["basket_penetration"].rank(pct=True)
            opportunities["sales_rank"] = opportunities["avg_monthly_sales"].rank(pct=True)
            opportunities["opportunity_score"] = opportunities["penetration_rank"] + (1 - opportunities["sales_rank"])

            strict_opportunities = opportunities[
                (opportunities["basket_penetration"] > opportunities["basket_penetration"].quantile(0.75)) &
                (opportunities["avg_monthly_sales"] < opportunities["avg_monthly_sales"].quantile(0.50))
            ].copy()

            if strict_opportunities.empty:
                strict_opportunities = opportunities.sort_values("opportunity_score", ascending=False).head(6).copy()

            top_three = strict_opportunities.sort_values("opportunity_score", ascending=False).head(3).copy()

            st.markdown("#### Top Hidden Revenue Drivers")
            for _, row in top_three.iterrows():
                st.markdown(
                    f"- **{row['Product']}**: Pair with popular products and feature in recommendations "
                    f"(purchase rate: {row['basket_penetration'] * 100:.1f}%)."
                )

            strict_opportunities["Recommended Action"] = "Pair with popular products; feature in recommendations"
            opp_display = strict_opportunities[[
                "Product", "segment", "avg_monthly_sales", "basket_penetration", "opportunity_score", "Recommended Action"
            ]]

            st.dataframe(
                opp_display.sort_values("opportunity_score", ascending=False),
                column_config={
                    "Product": "Product",
                    "segment": "Product Tier",
                    "avg_monthly_sales": st.column_config.NumberColumn("Average Monthly Sales", format="$%.2f"),
                    "basket_penetration": st.column_config.NumberColumn("Purchase Rate (%)", format="%.4f"),
                    "opportunity_score": st.column_config.NumberColumn("Opportunity Score", format="%.3f"),
                },
                hide_index=True,
                width="stretch",
            )

    except KeyError as e:
        st.error(f"❌ Missing required column in product data: {str(e)}")
        st.error("Please ensure your data contains the necessary product metrics.")
    except Exception as e:
        st.error(f"❌ Error displaying hidden opportunities: {str(e)}")
        st.error("Please try refreshing the page or re-uploading your data.")