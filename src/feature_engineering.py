import os
import sys
import pandas as pd
import numpy as np
from pathlib import Path

# Add src to python path if run directly
sys.path.append(str(Path(__file__).resolve().parent.parent))

from src.config import (
    PROCESSED_DATA_DIR, PREDICTION_START,
    COL_INVOICE, COL_STOCKCODE, COL_QTY, COL_DATE, COL_PRICE,
    COL_CUSTOMER, COL_COUNTRY
)

def engineer_features(cutoff_date: str = PREDICTION_START) -> pd.DataFrame:
    """
    Engineers customer-level RFM and activity features from transactions before the cutoff date,
    and calculates actual revenue in the prediction horizon after the cutoff date.
    """
    cleaned_path = PROCESSED_DATA_DIR / "cleaned_transactions.csv"
    if not cleaned_path.exists():
        raise FileNotFoundError(f"Cleaned transactions file not found at {cleaned_path}. Run clean_data.py first.")
        
    print(f"Loading cleaned transactions from {cleaned_path}...")
    df = pd.read_csv(cleaned_path)
    
    # Parse dates
    df[COL_DATE] = pd.to_datetime(df[COL_DATE])
    
    # Create revenue column
    df["Revenue"] = df[COL_QTY] * df[COL_PRICE]
    
    cutoff = pd.to_datetime(cutoff_date)
    print(f"Splitting transactions using cutoff date: {cutoff.strftime('%Y-%m-%d')}")
    
    # Split datasets
    df_obs = df[df[COL_DATE] < cutoff].copy()
    df_pred = df[df[COL_DATE] >= cutoff].copy()
    
    print(f"Observation window transactions: {len(df_obs)}")
    print(f"Prediction window transactions: {len(df_pred)}")
    
    if len(df_obs) == 0:
        raise ValueError("Observation window is empty! Check your cutoff date or raw transactions.")
        
    # Aggregate observation features
    print("Aggregating customer features in observation window...")
    
    # Helper to count returns/cancellations
    df_obs["IsCancellation"] = df_obs[COL_INVOICE].astype(str).str.startswith("C")
    
    # Group by CustomerID
    customer_groups = df_obs.groupby(COL_CUSTOMER)
    
    # Basic Aggregations
    agg_df = customer_groups.agg(
        Total_Revenue=("Revenue", "sum"),
        Total_Quantity=("Quantity", "sum"),
        Unique_Products=(COL_STOCKCODE, "nunique"),
        First_Purchase=(COL_DATE, "min"),
        Last_Purchase=(COL_DATE, "max"),
        Order_Count=(COL_INVOICE, "nunique"),
        Cancellation_Count=("IsCancellation", "sum"),
        Country=(COL_COUNTRY, "first")  # Country is usually uniform per customer
    ).reset_index()
    
    # Calculate active months
    active_months = df_obs.groupby([COL_CUSTOMER, df_obs[COL_DATE].dt.to_period("M")]).size().reset_index()
    active_months_count = active_months.groupby(COL_CUSTOMER).size().rename("Active_Months").reset_index()
    agg_df = pd.merge(agg_df, active_months_count, on=COL_CUSTOMER, how="left")
    
    # Detailed engineered metrics
    agg_df["Recency"] = (agg_df["Last_Purchase"] - agg_df["First_Purchase"]).dt.days
    agg_df["Recency_Days"] = (cutoff - agg_df["Last_Purchase"]).dt.days
    agg_df["Customer_Tenure"] = (cutoff - agg_df["First_Purchase"]).dt.days
    
    # Frequency is defined as number of repeat purchases (Order_Count - 1)
    agg_df["Frequency"] = (agg_df["Order_Count"] - 1).clip(lower=0)
    
    # Average Order Value (AOV)
    # AOV should be based on net positive orders. Let's compute average spend per order.
    # If a customer has returns but no positive orders, AOV is 0.
    agg_df["AOV"] = np.where(
        agg_df["Order_Count"] > 0,
        agg_df["Total_Revenue"] / agg_df["Order_Count"],
        0.0
    )
    
    # Return rate based on cancellation invoices divided by order count
    agg_df["Return_Rate"] = np.where(
        agg_df["Order_Count"] > 0,
        agg_df["Cancellation_Count"] / agg_df["Order_Count"],
        0.0
    )
    
    # Average days between purchases
    # Recency / Frequency for repeat buyers, else Customer_Tenure
    agg_df["Avg_Days_Between"] = np.where(
        agg_df["Frequency"] > 0,
        agg_df["Recency"] / agg_df["Frequency"],
        agg_df["Customer_Tenure"]
    )
    
    # Save last purchase date string for display
    agg_df["Last_Purchase_Date"] = agg_df["Last_Purchase"].dt.strftime("%Y-%m-%d")
    
    print(f"Engineered features for {len(agg_df)} distinct customers.")
    
    # Calculate actual revenue in the prediction horizon
    print("Calculating actual target revenue in prediction window...")
    pred_revenue = df_pred.groupby(COL_CUSTOMER)["Revenue"].sum().rename("Target_Revenue").reset_index()
    
    # Merge observation features with prediction target
    final_df = pd.merge(agg_df, pred_revenue, on=COL_CUSTOMER, how="left")
    
    # Fill target revenue with 0 for customers who did not purchase in the holdout window
    final_df["Target_Revenue"] = final_df["Target_Revenue"].fillna(0.0)
    
    # Output to processed folder
    output_path = PROCESSED_DATA_DIR / "customer_features.csv"
    final_df.to_csv(output_path, index=False)
    print(f"Saved customer features table to {output_path}")
    
    return final_df

if __name__ == "__main__":
    engineer_features()
