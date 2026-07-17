import os
import sys
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
from pathlib import Path

# Add src to python path if run directly
sys.path.append(str(Path(__file__).resolve().parent.parent))

from src.config import (
    PROCESSED_DATA_DIR, POWERBI_DIR, FIGURES_DIR,
    COL_INVOICE, COL_STOCKCODE, COL_DESC, COL_QTY, COL_DATE, COL_PRICE,
    COL_CUSTOMER, COL_COUNTRY
)

def export_powerbi_tables():
    """Generates and exports data tables optimized for Power BI import (star-schema structure)."""
    # Load files
    transactions_path = PROCESSED_DATA_DIR / "cleaned_transactions.csv"
    recs_path = PROCESSED_DATA_DIR / "retention_recommendations.csv"
    summary_path = PROCESSED_DATA_DIR / "segment_summary.csv"
    
    if not (transactions_path.exists() and recs_path.exists()):
        raise FileNotFoundError("Cleaned transactions or retention recommendations not found. Run pipeline steps first.")
        
    print("Loading data for Power BI export...")
    df_trans = pd.read_csv(transactions_path)
    df_recs = pd.read_csv(recs_path)
    
    df_trans[COL_DATE] = pd.to_datetime(df_trans[COL_DATE])
    
    # 1. Create dim_date
    print("Creating dim_date table...")
    min_date = df_trans[COL_DATE].min().floor('D')
    max_date = df_trans[COL_DATE].max().ceil('D')
    date_range = pd.date_range(start=min_date, end=max_date, freq='D')
    
    dim_date = pd.DataFrame({
        "DateKey": date_range.strftime("%Y%m%d").astype(int),
        "Date": date_range,
        "Year": date_range.year,
        "Quarter": date_range.quarter,
        "Month": date_range.month,
        "MonthName": date_range.strftime("%B"),
        "Day": date_range.day,
        "DayOfWeek": date_range.dayofweek + 1,  # 1-7 (Mon-Sun)
        "DayName": date_range.strftime("%A"),
        "WeekOfYear": date_range.isocalendar().week
    })
    dim_date.to_csv(POWERBI_DIR / "dim_date.csv", index=False)
    
    # 2. Create dim_products
    print("Creating dim_products table...")
    dim_products = df_trans[[COL_STOCKCODE, COL_DESC]].dropna().drop_duplicates(subset=[COL_STOCKCODE])
    dim_products = dim_products.rename(columns={
        COL_STOCKCODE: "ProductKey",
        COL_DESC: "ProductName"
    })
    dim_products.to_csv(POWERBI_DIR / "dim_products.csv", index=False)
    
    # 3. Create dim_customers
    print("Creating dim_customers table...")
    dim_customers = df_recs[[
        "CustomerID", "Total_Revenue", "Total_Quantity", "Unique_Products",
        "Order_Count", "Recency", "Recency_Days", "Customer_Tenure",
        "Frequency", "AOV", "Return_Rate", "Avg_Days_Between", "Country",
        "Segment", "Predicted_CLV", "CLV_Category", "Recommended_Action",
        "Recommendation_Explanation", "Priority_Level"
    ]].copy()
    dim_customers = dim_customers.rename(columns={
        "CustomerID": "CustomerKey"
    })
    dim_customers.to_csv(POWERBI_DIR / "dim_customers.csv", index=False)
    
    # 4. Create fact_transactions
    print("Creating fact_transactions table...")
    fact_transactions = df_trans.copy()
    fact_transactions["DateKey"] = fact_transactions[COL_DATE].dt.strftime("%Y%m%d").astype(int)
    fact_transactions["Revenue"] = fact_transactions[COL_QTY] * fact_transactions[COL_PRICE]
    
    fact_transactions = fact_transactions.rename(columns={
        COL_INVOICE: "InvoiceNo",
        COL_STOCKCODE: "ProductKey",
        COL_CUSTOMER: "CustomerKey",
        COL_QTY: "Quantity",
        COL_PRICE: "UnitPrice"
    })
    
    # Keep only foreign keys and transactional measures
    fact_transactions = fact_transactions[[
        "InvoiceNo", "DateKey", "CustomerKey", "ProductKey", "Quantity", "UnitPrice", "Revenue"
    ]]
    fact_transactions.to_csv(POWERBI_DIR / "fact_transactions.csv", index=False)
    
    # Copy other tables to powerbi folder for clean delivery
    df_recs.to_csv(POWERBI_DIR / "customer_clv_and_recommendations.csv", index=False)
    if summary_path.exists():
        pd.read_csv(summary_path).to_csv(POWERBI_DIR / "segment_summary.csv", index=False)
        
    print(f"Exported Power BI CSVs successfully to {POWERBI_DIR}")


def generate_visualizations():
    """Generates static Matplotlib plots and saves them to the figures/ directory."""
    print("Generating figures and plots...")
    
    # Set plot styles
    plt.style.use('seaborn-v0_8-whitegrid' if 'seaborn-v0_8-whitegrid' in plt.style.available else 'default')
    
    # Load dataset
    clv_path = PROCESSED_DATA_DIR / "retention_recommendations.csv"
    trans_path = PROCESSED_DATA_DIR / "cleaned_transactions.csv"
    summary_path = PROCESSED_DATA_DIR / "segment_summary.csv"
    
    if not (clv_path.exists() and trans_path.exists()):
        print("Missing dataset files for visualization generation. Skipping.")
        return
        
    df_clv = pd.read_csv(clv_path)
    df_trans = pd.read_csv(trans_path)
    df_trans["InvoiceDate"] = pd.to_datetime(df_trans["InvoiceDate"])
    df_trans["Revenue"] = df_trans["Quantity"] * df_trans["UnitPrice"]
    
    # 1. Monthly Revenue Trend
    plt.figure(figsize=(10, 5))
    try:
        monthly_rev = df_trans.set_index("InvoiceDate").resample("ME")["Revenue"].sum()
    except ValueError:
        monthly_rev = df_trans.set_index("InvoiceDate").resample("M")["Revenue"].sum()
    monthly_rev.plot(kind="line", marker="o", color="#3182bd", linewidth=2.5)
    plt.title("Monthly Net Revenue Trend", fontsize=14, fontweight='bold', pad=15)
    plt.xlabel("Month", fontsize=12)
    plt.ylabel("Revenue (£)", fontsize=12)
    plt.tight_layout()
    plt.savefig(FIGURES_DIR / "monthly_revenue_trend.png", dpi=150)
    plt.close()
    
    # 2. Revenue by Country (Top 10)
    plt.figure(figsize=(10, 5))
    country_rev = df_trans.groupby("Country")["Revenue"].sum().sort_values(ascending=False).head(10)
    country_rev.plot(kind="barh", color="#1f77b4").invert_yaxis()
    plt.title("Top 10 Countries by Net Revenue", fontsize=14, fontweight='bold', pad=15)
    plt.xlabel("Revenue (£)", fontsize=12)
    plt.ylabel("Country", fontsize=12)
    plt.tight_layout()
    plt.savefig(FIGURES_DIR / "revenue_by_country.png", dpi=150)
    plt.close()
    
    # 3. Top Products by Quantity sold
    plt.figure(figsize=(10, 5))
    top_prod = df_trans.groupby("Description")["Quantity"].sum().sort_values(ascending=False).head(10)
    top_prod.plot(kind="bar", color="#2ca02c")
    plt.title("Top 10 Products by Quantity Sold", fontsize=14, fontweight='bold', pad=15)
    plt.xlabel("Product Description", fontsize=10)
    plt.ylabel("Total Quantity", fontsize=12)
    plt.xticks(rotation=45, ha="right")
    plt.tight_layout()
    plt.savefig(FIGURES_DIR / "top_products.png", dpi=150)
    plt.close()
    
    # 4. RFM Segment Distribution
    plt.figure(figsize=(10, 5))
    segment_counts = df_clv["Segment"].value_counts()
    segment_counts.plot(kind="bar", color="#9467bd")
    plt.title("Customer Count by RFM Segment", fontsize=14, fontweight='bold', pad=15)
    plt.xlabel("Segment", fontsize=12)
    plt.ylabel("Number of Customers", fontsize=12)
    plt.xticks(rotation=30, ha="right")
    plt.tight_layout()
    plt.savefig(FIGURES_DIR / "rfm_segment_distribution.png", dpi=150)
    plt.close()
    
    # 5. Revenue by Segment
    if summary_path.exists():
        df_sum = pd.read_csv(summary_path)
        plt.figure(figsize=(10, 5))
        plt.bar(df_sum["Segment"], df_sum["Total_Revenue"], color="#ff7f0e")
        plt.title("Net Revenue by RFM Segment", fontsize=14, fontweight='bold', pad=15)
        plt.xlabel("Segment", fontsize=12)
        plt.ylabel("Total Historical Revenue (£)", fontsize=12)
        plt.xticks(rotation=30, ha="right")
        plt.tight_layout()
        plt.savefig(FIGURES_DIR / "revenue_by_segment.png", dpi=150)
        plt.close()
        
    # 6. Predicted CLV Distribution
    plt.figure(figsize=(10, 5))
    plt.hist(df_clv["Predicted_CLV"], bins=50, range=(0, 5000), color="#17becf", edgecolor='black', alpha=0.7)
    plt.title("Distribution of Predicted CLV (Capped at £5,000)", fontsize=14, fontweight='bold', pad=15)
    plt.xlabel("Predicted CLV (£)", fontsize=12)
    plt.ylabel("Number of Customers", fontsize=12)
    plt.tight_layout()
    plt.savefig(FIGURES_DIR / "clv_distribution.png", dpi=150)
    plt.close()
    
    # 7. Actual vs Predicted CLV
    plt.figure(figsize=(8, 8))
    # Sample customers who have positive actual revenue or predicted to see detail clearly
    subset = df_clv[(df_clv["Target_Revenue"] > 0) | (df_clv["Predicted_CLV"] > 0)]
    plt.scatter(subset["Predicted_CLV"], subset["Target_Revenue"], alpha=0.5, color="#bcbd22")
    # Draw 45-degree reference line
    max_val = max(subset["Predicted_CLV"].max(), subset["Target_Revenue"].max())
    plt.plot([0, 10000], [0, 10000], 'r--', label='Perfect Prediction')
    plt.xlim(0, 10000)
    plt.ylim(0, 10000)
    plt.title("Actual vs Predicted Holdout Revenue (£)", fontsize=14, fontweight='bold', pad=15)
    plt.xlabel("Predicted CLV (100 Days)", fontsize=12)
    plt.ylabel("Actual Revenue (100 Days)", fontsize=12)
    plt.legend()
    plt.tight_layout()
    plt.savefig(FIGURES_DIR / "actual_vs_predicted.png", dpi=150)
    plt.close()
    
    # 8. Model Residual Chart
    plt.figure(figsize=(10, 5))
    plt.scatter(df_clv["Predicted_CLV"], df_clv["Residual"], alpha=0.5, color="#d62728")
    plt.axhline(y=0, color='black', linestyle='--')
    plt.xlim(0, 5000)
    plt.ylim(-5000, 5000)
    plt.title("Model Residuals vs Predicted CLV", fontsize=14, fontweight='bold', pad=15)
    plt.xlabel("Predicted CLV (£)", fontsize=12)
    plt.ylabel("Residual Error (Actual - Predicted) (£)", fontsize=12)
    plt.tight_layout()
    plt.savefig(FIGURES_DIR / "model_residuals.png", dpi=150)
    plt.close()
    
    print(f"Generated and saved all static figures to {FIGURES_DIR}")

def main():
    export_powerbi_tables()
    generate_visualizations()

if __name__ == "__main__":
    main()
