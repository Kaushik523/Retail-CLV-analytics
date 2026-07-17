import os
import sys
import pandas as pd
import numpy as np
from pathlib import Path

# Add src to python path if run directly
sys.path.append(str(Path(__file__).resolve().parent.parent))

from src.config import PROCESSED_DATA_DIR, SEGMENT_RECOMMENDATIONS

def get_rfm_scores(df: pd.DataFrame) -> pd.DataFrame:
    """Computes R, F, and M scores using rank-based quantiles (1 to 5)."""
    # Recency_Days: lower is better, so rank descending
    df["R_Score"] = pd.qcut(
        df["Recency_Days"].rank(method="first", ascending=False),
        5,
        labels=[1, 2, 3, 4, 5]
    ).astype(int)
    
    # Frequency: higher is better, so rank ascending
    df["F_Score"] = pd.qcut(
        df["Frequency"].rank(method="first", ascending=True),
        5,
        labels=[1, 2, 3, 4, 5]
    ).astype(int)
    
    # Total_Revenue: higher is better, so rank ascending
    df["M_Score"] = pd.qcut(
        df["Total_Revenue"].rank(method="first", ascending=True),
        5,
        labels=[1, 2, 3, 4, 5]
    ).astype(int)
    
    return df

def map_segment(row) -> str:
    """Maps R, F, M scores to standard business segments."""
    r, f, m = row["R_Score"], row["F_Score"], row["M_Score"]
    
    # Champions: Recent, frequent, high spenders
    if r in [4, 5] and f in [4, 5] and m in [4, 5]:
        return "Champions"
    
    # Loyal Customers: Consistent buyers
    if r in [3, 4, 5] and f in [3, 4, 5] and m in [3, 4, 5]:
        return "Loyal Customers"
        
    # Potential Loyalists: Recent, average frequency
    if r in [4, 5] and f in [2, 3] and m in [2, 3, 4, 5]:
        return "Potential Loyalists"
        
    # New Customers: Recent, low frequency
    if r in [4, 5] and f == 1:
        return "New Customers"
        
    # Promising: Recent first-time, low spend
    if r in [3, 4] and f == 1:
        return "Promising"
        
    # Need Attention: Average recency and frequency
    if r in [2, 3] and f in [2, 3] and m in [2, 3, 4]:
        return "Need Attention"
        
    # At Risk: Frequent but long inactive
    if r in [1, 2] and f in [3, 4, 5] and m in [3, 4, 5]:
        return "At Risk"
        
    # Can't Lose Them: High spend, long inactive
    if r in [1, 2] and f in [4, 5] and m in [4, 5]:
        return "Can't Lose Them"
        
    # Hibernating: Long inactive, low spend
    return "Hibernating"

def segment_customers() -> pd.DataFrame:
    """Segments customers based on RFM scores and generates summary reports."""
    features_path = PROCESSED_DATA_DIR / "customer_features.csv"
    if not features_path.exists():
        raise FileNotFoundError(f"Customer features file not found at {features_path}. Run feature_engineering.py first.")
        
    print(f"Loading customer features from {features_path}...")
    df = pd.read_csv(features_path)
    
    # Add RFM scores
    df = get_rfm_scores(df)
    
    # Map to segment
    df["Segment"] = df.apply(map_segment, axis=1)
    
    # Save the segmented customer table
    segmented_path = PROCESSED_DATA_DIR / "customer_segments.csv"
    df.to_csv(segmented_path, index=False)
    print(f"Saved segmented customer table to {segmented_path}")
    
    # Generate segment summary
    total_customers = len(df)
    total_revenue = df["Total_Revenue"].sum()
    
    summary = df.groupby("Segment").agg(
        Customer_Count=("CustomerID", "count"),
        Total_Revenue=("Total_Revenue", "sum"),
        Avg_Recency=("Recency_Days", "mean"),
        Avg_Frequency=("Frequency", "mean"),
        Avg_Monetary=("AOV", "mean")
    ).reset_index()
    
    summary["Pct_Customers"] = (summary["Customer_Count"] / total_customers) * 100
    summary["Pct_Revenue"] = (summary["Total_Revenue"] / total_revenue) * 100
    
    # Sort by total revenue descending
    summary = summary.sort_values(by="Total_Revenue", ascending=False)
    
    summary_path = PROCESSED_DATA_DIR / "segment_summary.csv"
    summary.to_csv(summary_path, index=False)
    print(f"Saved segment summary table to {summary_path}")
    
    # Print segments summary to console
    print("\nSegment Summary:")
    print(summary.to_string(index=False))
    
    return df

if __name__ == "__main__":
    segment_customers()
