import os
import sys
import pandas as pd
import numpy as np
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st
from pathlib import Path

# Add project root to path
PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.append(str(PROJECT_ROOT))

# Page config
st.set_page_config(
    page_title="Retail Customer Lifetime Value Analytics",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom Styling for Glassmorphism and modern colors
st.markdown("""
<style>
    /* Metric Cards Styling */
    .metric-card {
        background: rgba(255, 255, 255, 0.7);
        backdrop-filter: blur(10px);
        -webkit-backdrop-filter: blur(10px);
        border: 1px solid rgba(255, 255, 255, 0.2);
        border-radius: 12px;
        padding: 20px;
        box-shadow: 0 8px 32px 0 rgba(31, 38, 135, 0.08);
        text-align: center;
    }
    .metric-label {
        font-size: 0.9rem;
        color: #7f8c8d;
        text-transform: uppercase;
        font-weight: 600;
        margin-bottom: 5px;
    }
    .metric-value {
        font-size: 2rem;
        font-weight: 700;
        color: #2c3e50;
    }
    .main {
        background-color: #f8f9fa;
    }
</style>
""", unsafe_type=True)

# Helper to load dataset safely
@st.cache_data
def load_data():
    trans_path = PROJECT_ROOT / "data" / "processed" / "cleaned_transactions.csv"
    clv_path = PROJECT_ROOT / "data" / "processed" / "retention_recommendations.csv"
    summary_path = PROJECT_ROOT / "data" / "processed" / "segment_summary.csv"
    
    if not (trans_path.exists() and clv_path.exists()):
        st.error("Processed datasets not found! Please run the pipeline script first: `python src/pipeline.py`")
        st.stop()
        
    df_trans = pd.read_csv(trans_path)
    df_clv = pd.read_csv(clv_path)
    df_sum = pd.read_csv(summary_path)
    
    df_trans["InvoiceDate"] = pd.to_datetime(df_trans["InvoiceDate"])
    df_trans["Revenue"] = df_trans["Quantity"] * df_trans["UnitPrice"]
    
    return df_trans, df_clv, df_sum

# Load datasets
df_trans, df_clv, df_sum = load_data()

# App Title & Header
st.title("📊 Retail Customer Lifetime Value (CLV) & RFM Analytics")
st.markdown("### Strategic Retention and Predictive Value Dashboard")
st.write("---")

# Sidebar Filters
st.sidebar.header("Global Filters")

# Country filter
countries = sorted(df_trans["Country"].unique())
selected_countries = st.sidebar.multiselect("Select Countries", countries, default=["United Kingdom", "Germany", "France"])

# If none selected, use all
if not selected_countries:
    selected_countries = countries
    
# Filtered data
df_trans_filt = df_trans[df_trans["Country"].isin(selected_countries)]
df_clv_filt = df_clv[df_clv["Country"].isin(selected_countries)]

# Date range in data
min_date = df_trans_filt["InvoiceDate"].min()
max_date = df_trans_filt["InvoiceDate"].max()

st.sidebar.markdown(f"**Data Range:**  \n`{min_date.strftime('%Y-%m-%d')}` to `{max_date.strftime('%Y-%m-%d')}`")
st.sidebar.markdown(f"**Cohort Cutoff Date:**  \n`2011-09-01`")

# Tabs
tab_exec, tab_seg, tab_clv, tab_retention, tab_explorer = st.tabs([
    "📈 Executive Overview",
    "🎯 RFM Segmentation",
    "🔮 CLV Predictions",
    "🛡️ Retention Opportunities",
    "🔍 Customer Explorer"
])

# ==========================================
# TAB 1: EXECUTIVE OVERVIEW
# ==========================================
with tab_exec:
    st.header("Executive Overview")
    
    # KPIs
    kpi_col1, kpi_col2, kpi_col3, kpi_col4, kpi_col5 = st.columns(5)
    
    total_rev = df_trans_filt["Revenue"].sum()
    total_cust = df_clv_filt["CustomerID"].nunique()
    total_orders = df_trans_filt["InvoiceNo"].nunique()
    aov = total_rev / total_orders if total_orders > 0 else 0
    predicted_future = df_clv_filt["Predicted_CLV"].sum()
    
    with kpi_col1:
        st.markdown(f"""
        <div class="metric-card">
            <div class="metric-label">Total Revenue (Net)</div>
            <div class="metric-value">£{total_rev:,.2f}</div>
        </div>
        """, unsafe_type=True)
    with kpi_col2:
        st.markdown(f"""
        <div class="metric-card">
            <div class="metric-label">Active Customers</div>
            <div class="metric-value">{total_cust:,}</div>
        </div>
        """, unsafe_type=True)
    with kpi_col3:
        st.markdown(f"""
        <div class="metric-card">
            <div class="metric-label">Total Orders</div>
            <div class="metric-value">{total_orders:,}</div>
        </div>
        """, unsafe_type=True)
    with kpi_col4:
        st.markdown(f"""
        <div class="metric-card">
            <div class="metric-label">Avg Order Value (AOV)</div>
            <div class="metric-value">£{aov:,.2f}</div>
        </div>
        """, unsafe_type=True)
    with kpi_col5:
        st.markdown(f"""
        <div class="metric-card">
            <div class="metric-label">Predicted 100D Value</div>
            <div class="metric-value" style="color: #27ae60;">£{predicted_future:,.2f}</div>
        </div>
        """, unsafe_type=True)
        
    st.write("---")
    
    # Charts Row 1
    col_trend, col_geo = st.columns(2)
    
    with col_trend:
        st.subheader("Monthly Net Revenue Trend")
        try:
            monthly_rev = df_trans_filt.set_index("InvoiceDate").resample("ME")["Revenue"].sum().reset_index()
        except ValueError:
            monthly_rev = df_trans_filt.set_index("InvoiceDate").resample("M")["Revenue"].sum().reset_index()
            
        fig_trend = px.line(
            monthly_rev, 
            x="InvoiceDate", 
            y="Revenue",
            labels={"InvoiceDate": "Month", "Revenue": "Revenue (£)"},
            template="plotly_white",
            color_discrete_sequence=["#3182bd"]
        )
        fig_trend.update_layout(margin=dict(l=20, r=20, t=10, b=20), height=350)
        st.plotly_chart(fig_trend, use_container_width=True)
        
    with col_geo:
        st.subheader("Revenue by Country")
        country_rev = df_trans_filt.groupby("Country")["Revenue"].sum().reset_index().sort_values(by="Revenue", ascending=False).head(10)
        
        fig_geo = px.bar(
            country_rev,
            y="Country",
            x="Revenue",
            orientation="h",
            labels={"Revenue": "Revenue (£)"},
            template="plotly_white",
            color_discrete_sequence=["#1f77b4"]
        )
        fig_geo.update_layout(margin=dict(l=20, r=20, t=10, b=20), height=350)
        # Invert y-axis to show highest on top
        fig_geo.update_yaxes(autorange="reversed")
        st.plotly_chart(fig_geo, use_container_width=True)
        
    # Charts Row 2 (Top Products)
    st.subheader("Top 10 Products by Quantity Sold")
    top_prod = df_trans_filt.groupby("Description")["Quantity"].sum().reset_index().sort_values(by="Quantity", ascending=False).head(10)
    fig_prod = px.bar(
        top_prod,
        x="Description",
        y="Quantity",
        labels={"Description": "Product Name", "Quantity": "Units Sold"},
        template="plotly_white",
        color_discrete_sequence=["#2ca02c"]
    )
    fig_prod.update_layout(margin=dict(l=20, r=20, t=20, b=20), height=300)
    st.plotly_chart(fig_prod, use_container_width=True)

# ==========================================
# TAB 2: RFM SEGMENTATION
# ==========================================
with tab_seg:
    st.header("RFM Customer Segmentation")
    
    seg_col1, seg_col2 = st.columns(2)
    
    with seg_col1:
        st.subheader("Segment Customer Distribution")
        seg_counts = df_clv_filt["Segment"].value_counts().reset_index()
        seg_counts.columns = ["Segment", "Count"]
        
        fig_seg_count = px.bar(
            seg_counts,
            x="Segment",
            y="Count",
            template="plotly_white",
            color="Segment",
            color_discrete_sequence=px.colors.qualitative.Prism
        )
        fig_seg_count.update_layout(margin=dict(l=20, r=20, t=10, b=20), height=380, showlegend=False)
        st.plotly_chart(fig_seg_count, use_container_width=True)
        
    with seg_col2:
        st.subheader("Revenue by Segment")
        seg_rev = df_clv_filt.groupby("Segment")["Total_Revenue"].sum().reset_index().sort_values(by="Total_Revenue", ascending=False)
        
        fig_seg_rev = px.bar(
            seg_rev,
            x="Segment",
            y="Total_Revenue",
            labels={"Total_Revenue": "Total Revenue (£)"},
            template="plotly_white",
            color="Segment",
            color_discrete_sequence=px.colors.qualitative.Prism
        )
        fig_seg_rev.update_layout(margin=dict(l=20, r=20, t=10, b=20), height=380, showlegend=False)
        st.plotly_chart(fig_seg_rev, use_container_width=True)
        
    st.subheader("Segment Summary Profiles")
    # Regenerate local summary based on filtered country data
    local_summary = df_clv_filt.groupby("Segment").agg(
        Customers=("CustomerID", "count"),
        Total_Revenue=("Total_Revenue", "sum"),
        Avg_Recency=("Recency_Days", "mean"),
        Avg_Frequency=("Frequency", "mean"),
        Avg_AOV=("AOV", "mean")
    ).reset_index()
    local_summary["% Customers"] = (local_summary["Customers"] / local_summary["Customers"].sum()) * 100
    local_summary["% Revenue"] = (local_summary["Total_Revenue"] / local_summary["Total_Revenue"].sum()) * 100
    
    st.dataframe(
        local_summary.style.format({
            "Total_Revenue": "£{:,.2f}",
            "Avg_Recency": "{:.1f} days",
            "Avg_Frequency": "{:.1f} repeats",
            "Avg_AOV": "£{:.2f}",
            "% Customers": "{:.1f}%",
            "% Revenue": "{:.1f}%"
        }),
        use_container_width=True
    )

# ==========================================
# TAB 3: CLV PREDICTIONS
# ==========================================
with tab_clv:
    st.header("Customer Lifetime Value Prediction Analysis")
    
    clv_kpi_col1, clv_kpi_col2, clv_kpi_col3 = st.columns(3)
    avg_pred_clv = df_clv_filt["Predicted_CLV"].mean()
    high_value_pct = (df_clv_filt["CLV_Category"] == "High Value").mean() * 100
    
    with clv_kpi_col1:
        st.markdown(f"""
        <div class="metric-card">
            <div class="metric-label">Sum of Predicted Future CLV</div>
            <div class="metric-value">£{predicted_future:,.2f}</div>
        </div>
        """, unsafe_type=True)
    with clv_kpi_col2:
        st.markdown(f"""
        <div class="metric-card">
            <div class="metric-label">Average Expected Future spend</div>
            <div class="metric-value">£{avg_pred_clv:,.2f}</div>
        </div>
        """, unsafe_type=True)
    with clv_kpi_col3:
        st.markdown(f"""
        <div class="metric-card">
            <div class="metric-label">High Value Customer Base</div>
            <div class="metric-value">{high_value_pct:.1f}%</div>
        </div>
        """, unsafe_type=True)
        
    st.write("---")
    
    clv_col1, clv_col2 = st.columns(2)
    
    with clv_col1:
        st.subheader("Distribution of Predicted CLV")
        # Filter for visualization purposes
        max_clv_vis = st.slider("Capping CLV in chart for readability", 50, 10000, 3000, 50)
        fig_clv_hist = px.histogram(
            df_clv_filt[df_clv_filt["Predicted_CLV"] <= max_clv_vis],
            x="Predicted_CLV",
            nbins=50,
            labels={"Predicted_CLV": "Predicted CLV (£)"},
            template="plotly_white",
            color_discrete_sequence=["#17becf"]
        )
        fig_clv_hist.update_layout(margin=dict(l=20, r=20, t=10, b=20), height=350)
        st.plotly_chart(fig_clv_hist, use_container_width=True)
        
    with clv_col2:
        st.subheader("CLV Value Category Breakdown")
        clv_pie_df = df_clv_filt["CLV_Category"].value_counts().reset_index()
        clv_pie_df.columns = ["CLV_Category", "Count"]
        
        fig_pie = px.pie(
            clv_pie_df,
            names="CLV_Category",
            values="Count",
            template="plotly_white",
            color_discrete_sequence=["#e74c3c", "#f1c40f", "#3498db"]
        )
        fig_pie.update_layout(margin=dict(l=20, r=20, t=10, b=20), height=350)
        st.plotly_chart(fig_pie, use_container_width=True)
        
    st.subheader("Actual Holdout Revenue vs Predicted CLV (100 Days)")
    # Draw actual vs predicted
    # Remove extreme outliers for scatter visibility
    scatter_subset = df_clv_filt[(df_clv_filt["Predicted_CLV"] < 10000) & (df_clv_filt["Target_Revenue"] < 10000)]
    fig_scatter = px.scatter(
        scatter_subset,
        x="Predicted_CLV",
        y="Target_Revenue",
        color="Segment",
        hover_data=["CustomerID", "Total_Revenue"],
        labels={"Predicted_CLV": "Predicted CLV (£)", "Target_Revenue": "Actual Holdout Spend (£)"},
        template="plotly_white"
    )
    # Add a reference line y=x
    fig_scatter.add_shape(
        type="line", line=dict(dash="dash", color="red"),
        x0=0, y0=0, x1=5000, y1=5000
    )
    fig_scatter.update_layout(margin=dict(l=20, r=20, t=10, b=20), height=400)
    st.plotly_chart(fig_scatter, use_container_width=True)

# ==========================================
# TAB 4: RETENTION OPPORTUNITIES
# ==========================================
with tab_retention:
    st.header("Strategic Retention Opportunities")
    st.markdown("Prioritized list of customers grouped by retention actions and value priority.")
    
    ret_col1, ret_col2 = st.columns([1, 4])
    
    with ret_col1:
        st.subheader("Filter Opportunities")
        selected_priorities = st.multiselect(
            "Select Priority Level",
            ["Critical", "High", "Medium", "Low"],
            default=["Critical", "High"]
        )
        selected_actions = st.multiselect(
            "Select Campaign Action",
            df_clv_filt["Recommended_Action"].unique(),
            default=df_clv_filt["Recommended_Action"].unique()
        )
        
    with ret_col2:
        st.subheader("Targeted Customer Action Panel")
        
        # Apply local filters
        df_ret_filt = df_clv_filt[
            (df_clv_filt["Priority_Level"].isin(selected_priorities)) &
            (df_clv_filt["Recommended_Action"].isin(selected_actions))
        ]
        
        display_cols = [
            "CustomerID", "Segment", "Total_Revenue", "Predicted_CLV",
            "CLV_Category", "Recommended_Action", "Priority_Level", "Country"
        ]
        
        st.markdown(f"Found **{len(df_ret_filt):,}** target customers matching criteria.")
        
        st.dataframe(
            df_ret_filt[display_cols].sort_values(by="Predicted_CLV", ascending=False).style.format({
                "Total_Revenue": "£{:,.2f}",
                "Predicted_CLV": "£{:,.2f}"
            }),
            use_container_width=True
        )

# ==========================================
# TAB 5: CUSTOMER EXPLORER
# ==========================================
with tab_explorer:
    st.header("Customer Profile Explorer")
    st.markdown("Search a Customer ID to view their transactional profile, RFM segmentation, and predicted CLV.")
    
    search_col1, search_col2 = st.columns([1, 3])
    
    with search_col1:
        # Search Box
        cust_list = sorted(df_clv["CustomerID"].astype(str).unique())
        selected_cust_id = st.selectbox("Select Customer ID", cust_list)
        
    with search_col2:
        if selected_cust_id:
            cust_id_num = int(selected_cust_id)
            cust_profile = df_clv[df_clv["CustomerID"] == cust_id_num].iloc[0]
            
            # Subtitle
            st.subheader(f"Profile: Customer #{selected_cust_id}")
            
            # Profile Details Grid
            prof_col1, prof_col2 = st.columns(2)
            
            with prof_col1:
                st.markdown(f"**Country:** `{cust_profile['Country']}`")
                st.markdown(f"**Customer Segment:** `{cust_profile['Segment']}` (RFM: {cust_profile['R_Score']}{cust_profile['F_Score']}{cust_profile['M_Score']})")
                st.markdown(f"**Customer Tenure:** `{cust_profile['Customer_Tenure']} days`")
                st.markdown(f"**Average Days Between Purchases:** `{cust_profile['Avg_Days_Between']:.1f} days`")
                st.markdown(f"**Return Rate:** `{cust_profile['Return_Rate']*100:.1f}%` of orders")
                
            with prof_col2:
                st.markdown(f"**Total Historical Spend:** `£{cust_profile['Total_Revenue']:,.2f}`")
                st.markdown(f"**Average Order Value (AOV):** `£{cust_profile['AOV']:,.2f}`")
                st.markdown(f"**Total Invoices:** `{cust_profile['Order_Count']}` orders")
                st.markdown(f"**Predicted Future Spend (100D):** `£{cust_profile['Predicted_CLV']:,.2f}` (`{cust_profile['CLV_Category']}`)")
                st.markdown(f"**Last Purchase Date:** `{cust_profile['Last_Purchase_Date']}`")
                
            st.write("---")
            st.markdown(f"### 🎯 Strategic Recommendation")
            st.success(f"**Recommended Campaign:** {cust_profile['Recommended_Action']} (Priority: **{cust_profile['Priority_Level']}**)")
            st.info(f"**Action Rationale:** {cust_profile['Recommendation_Explanation']}")
            
            # Show individual invoices
            st.write("---")
            st.markdown("#### Recent Transactions (Observation Window)")
            cust_tx = df_trans[df_trans["CustomerID"] == cust_id_num].sort_values(by="InvoiceDate", ascending=False)
            st.dataframe(
                cust_tx[["InvoiceNo", "InvoiceDate", "StockCode", "Description", "Quantity", "UnitPrice", "Revenue"]].style.format({
                    "UnitPrice": "£{:,.2f}",
                    "Revenue": "£{:,.2f}"
                }),
                use_container_width=True
            )
