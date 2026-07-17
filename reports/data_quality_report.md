# Data Quality & Cleaning Report

## Overview
* **Raw Row Count**: 541,909
* **Cleaned Row Count**: 401,556
* **Retention Rate**: 74.10%

## Removed Records by Reason
| Reason | Count | Description |
| :--- | :--- | :--- |
| Missing Customer ID | 135,080 | Dropped since customer tracking is not possible |
| Duplicate Rows | 5,225 | Dropped exact database duplicate records |
| Zero or Negative Price | 40 | Dropped free items, adjustments, or bad pricing values |
| Invalid Negative Quantity | 0 | Negative quantities not marked as cancellations (C*) |
| Extreme Quantities (>10k) | 4 | Dropped bulk outliers to avoid model skewing |
| Extreme Prices (>5k) | 4 | Dropped bulk price outliers |
| Invalid Dates | 0 | Dates that failed to parse correctly |

## Cleaned Dataset Metrics
* **Date Range**: 2010-12-01 08:26:00 to 2011-12-09 12:50:00
* **Unique Customers**: 4,370
* **Unique Invoices**: 22,178
* **Unique Products (SKUs)**: 3,683
* **Unique Countries**: 37
* **Total Cancellations/Returns (C*)**: 8,872
