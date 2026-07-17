import os
import sys
import json
import pandas as pd
import numpy as np
from pathlib import Path

# Add src to python path if run directly
sys.path.append(str(Path(__file__).resolve().parent.parent))

from src.config import (
    RAW_EXCEL_PATH, RAW_CSV_PATH, PROCESSED_DATA_DIR, REPORTS_DIR,
    COL_INVOICE, COL_STOCKCODE, COL_DESC, COL_QTY, COL_DATE, COL_PRICE,
    COL_CUSTOMER, COL_COUNTRY
)

def load_raw_data() -> pd.DataFrame:
    """Loads the raw data from either Excel or CSV path."""
    if RAW_EXCEL_PATH.exists():
        print(f"Loading raw data from Excel: {RAW_EXCEL_PATH}...")
        return pd.read_excel(RAW_EXCEL_PATH)
    elif RAW_CSV_PATH.exists():
        print(f"Loading raw data from CSV: {RAW_CSV_PATH}...")
        return pd.read_csv(RAW_CSV_PATH)
    else:
        raise FileNotFoundError("No raw data file found. Please run download_data.py first.")

def clean_data():
    """Cleans the raw transactions dataset and saves the output and data quality report."""
    df = load_raw_data()
    
    raw_row_count = len(df)
    print(f"Raw dataset shape: {df.shape}")
    
    # 1. Check for missing Customer IDs
    missing_customer_count = df[COL_CUSTOMER].isna().sum()
    df_clean = df.dropna(subset=[COL_CUSTOMER])
    df_clean = df_clean.copy()
    df_clean[COL_CUSTOMER] = df_clean[COL_CUSTOMER].astype(int)
    
    # 2. Check for duplicate rows
    duplicate_count = df_clean.duplicated().sum()
    df_clean = df_clean.drop_duplicates()
    
    # 3. Handle zero or negative prices
    invalid_price_count = (df_clean[COL_PRICE] <= 0).sum()
    df_clean = df_clean[df_clean[COL_PRICE] > 0]
    
    # 4. Handle negative quantities (cancellations and errors)
    # If Quantity < 0 and InvoiceNo starts with 'C', it's a cancellation.
    # If Quantity < 0 and InvoiceNo does NOT start with 'C', it's an invalid transaction.
    df_clean[COL_INVOICE] = df_clean[COL_INVOICE].astype(str)
    
    is_cancelled = df_clean[COL_INVOICE].str.startswith("C")
    is_negative_qty = df_clean[COL_QTY] < 0
    
    # Invalid negative quantity (not starting with C)
    invalid_neg_qty_count = (is_negative_qty & ~is_cancelled).sum()
    
    # Filter out invalid negative quantities
    df_clean = df_clean[~(is_negative_qty & ~is_cancelled)]
    
    # Let's check cancellations count
    cancellation_count = df_clean[df_clean[COL_INVOICE].str.startswith("C")].shape[0]
    
    # 5. Extreme value outliers
    # We remove transactions with extreme quantities (> 10000) or unit prices (> 5000)
    extreme_qty_count = (df_clean[COL_QTY].abs() > 10000).sum()
    extreme_price_count = (df_clean[COL_PRICE] > 5000).sum()
    
    df_clean = df_clean[df_clean[COL_QTY].abs() <= 10000]
    df_clean = df_clean[df_clean[COL_PRICE] <= 5000]
    
    # 6. Parse and validate transaction dates
    df_clean[COL_DATE] = pd.to_datetime(df_clean[COL_DATE])
    invalid_dates = df_clean[COL_DATE].isna().sum()
    df_clean = df_clean.dropna(subset=[COL_DATE])
    
    cleaned_row_count = len(df_clean)
    
    # Summary of metrics for report
    date_min = df_clean[COL_DATE].min().strftime("%Y-%m-%d %H:%M:%S")
    date_max = df_clean[COL_DATE].max().strftime("%Y-%m-%d %H:%M:%S")
    num_customers = df_clean[COL_CUSTOMER].nunique()
    num_invoices = df_clean[COL_INVOICE].nunique()
    num_products = df_clean[COL_STOCKCODE].nunique()
    num_countries = df_clean[COL_COUNTRY].nunique()
    
    quality_report = {
        "raw_row_count": raw_row_count,
        "cleaned_row_count": cleaned_row_count,
        "removed_records": {
            "missing_customer_id": int(missing_customer_count),
            "duplicate_rows": int(duplicate_count),
            "zero_or_negative_price": int(invalid_price_count),
            "invalid_negative_quantity": int(invalid_neg_qty_count),
            "extreme_quantities": int(extreme_qty_count),
            "extreme_prices": int(extreme_price_count),
            "invalid_dates": int(invalid_dates)
        },
        "metrics": {
            "date_range_start": date_min,
            "date_range_end": date_max,
            "unique_customers": int(num_customers),
            "unique_invoices": int(num_invoices),
            "unique_products": int(num_products),
            "unique_countries": int(num_countries),
            "total_cancellations": int(cancellation_count)
        }
    }
    
    # Save cleaned transactions
    cleaned_output_path = PROCESSED_DATA_DIR / "cleaned_transactions.csv"
    print(f"Saving cleaned dataset to {cleaned_output_path}...")
    df_clean.to_csv(cleaned_output_path, index=False)
    
    # Save report as JSON
    report_json_path = REPORTS_DIR / "data_quality_report.json"
    with open(report_json_path, "w") as f:
        json.dump(quality_report, f, indent=4)
    print(f"Saving data quality report (JSON) to {report_json_path}...")
    
    # Save report as Markdown
    report_md_path = REPORTS_DIR / "data_quality_report.md"
    with open(report_md_path, "w") as f:
        f.write("# Data Quality & Cleaning Report\n\n")
        f.write("## Overview\n")
        f.write(f"* **Raw Row Count**: {raw_row_count:,}\n")
        f.write(f"* **Cleaned Row Count**: {cleaned_row_count:,}\n")
        f.write(f"* **Retention Rate**: {cleaned_row_count / raw_row_count * 100:.2f}%\n\n")
        
        f.write("## Removed Records by Reason\n")
        f.write("| Reason | Count | Description |\n")
        f.write("| :--- | :--- | :--- |\n")
        f.write(f"| Missing Customer ID | {missing_customer_count:,} | Dropped since customer tracking is not possible |\n")
        f.write(f"| Duplicate Rows | {duplicate_count:,} | Dropped exact database duplicate records |\n")
        f.write(f"| Zero or Negative Price | {invalid_price_count:,} | Dropped free items, adjustments, or bad pricing values |\n")
        f.write(f"| Invalid Negative Quantity | {invalid_neg_qty_count:,} | Negative quantities not marked as cancellations (C*) |\n")
        f.write(f"| Extreme Quantities (>10k) | {extreme_qty_count:,} | Dropped bulk outliers to avoid model skewing |\n")
        f.write(f"| Extreme Prices (>5k) | {extreme_price_count:,} | Dropped bulk price outliers |\n")
        f.write(f"| Invalid Dates | {invalid_dates:,} | Dates that failed to parse correctly |\n\n")
        
        f.write("## Cleaned Dataset Metrics\n")
        f.write(f"* **Date Range**: {date_min} to {date_max}\n")
        f.write(f"* **Unique Customers**: {num_customers:,}\n")
        f.write(f"* **Unique Invoices**: {num_invoices:,}\n")
        f.write(f"* **Unique Products (SKUs)**: {num_products:,}\n")
        f.write(f"* **Unique Countries**: {num_countries:,}\n")
        f.write(f"* **Total Cancellations/Returns (C*)**: {cancellation_count:,}\n")
        
    print(f"Saving data quality report (Markdown) to {report_md_path}...")
    
if __name__ == "__main__":
    clean_data()
