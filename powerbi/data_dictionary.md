# Data Dictionary: Retail Customer Lifetime Value Analytics

This document lists the tables exported for Power BI integration, including field names, data types, keys, and descriptions.

---

## 1. Table: `fact_transactions`
Contains transaction-level records of customer purchases. This is the central fact table in the star schema.

| Column Name | Data Type | Key Type | Description |
| :--- | :--- | :--- | :--- |
| **InvoiceNo** | Text | - | Unique 6-digit identifier for the transaction. If starts with 'C', it represents a cancellation/return. |
| **DateKey** | Integer | Foreign Key | Reference key to `dim_date` in `YYYYMMDD` format. |
| **CustomerKey** | Integer | Foreign Key | Reference key to `dim_customers`. |
| **ProductKey** | Text | Foreign Key | Reference key to `dim_products`. |
| **Quantity** | Integer | - | Number of items in the transaction. Negative values represent returns. |
| **UnitPrice** | Decimal | - | Price per single item in GBP (£). |
| **Revenue** | Decimal | - | Calculated line revenue: `Quantity * UnitPrice`. |

---

## 2. Table: `dim_customers`
Contains customer profiles, historical activity features, RFM segments, ML predictions, and marketing retention strategies.

| Column Name | Data Type | Key Type | Description |
| :--- | :--- | :--- | :--- |
| **CustomerKey** | Integer | Primary Key | Unique identifier for the customer (originally `CustomerID`). |
| **Total_Revenue** | Decimal | - | Net historical revenue generated in the observation window. |
| **Total_Quantity** | Integer | - | Cumulative number of units purchased in the observation window. |
| **Unique_Products** | Integer | - | Number of unique product types (SKUs) bought. |
| **Order_Count** | Integer | - | Total number of unique orders placed. |
| **Recency** | Integer | - | Days between the customer's first purchase and last purchase. |
| **Recency_Days** | Integer | - | Days since last purchase to cutoff date. Higher means longer inactive. |
| **Customer_Tenure** | Integer | - | Days between the customer's first purchase and cutoff date. |
| **Frequency** | Integer | - | Repeat purchase count (Order_Count - 1). |
| **AOV** | Decimal | - | Average Order Value (£) in observation period. |
| **Return_Rate** | Decimal | - | Proportion of orders that were cancellations/returns. |
| **Avg_Days_Between**| Decimal | - | Average days between repeat orders. |
| **Country** | Text | - | The customer's country of registration. |
| **Segment** | Text | - | RFM segment assignment (e.g., Champions, Loyal Customers, At Risk). |
| **Predicted_CLV** | Decimal | - | Predicted spend for the customer in the next 100-day Prediction Horizon. |
| **CLV_Category** | Text | - | Classification based on predicted CLV (High Value, Medium Value, Low Value). |
| **Recommended_Action** | Text | - | Marketing retention program assigned to the customer. |
| **Recommendation_Explanation** | Text | - | Rationale for assigning this recommendation. |
| **Priority_Level** | Text | - | Action urgency tier (Critical, High, Medium, Low). |

---

## 3. Table: `dim_products`
Product catalog metadata.

| Column Name | Data Type | Key Type | Description |
| :--- | :--- | :--- | :--- |
| **ProductKey** | Text | Primary Key | Unique product SKU code (originally `StockCode`). |
| **ProductName** | Text | - | Description of the product. |

---

## 4. Table: `dim_date`
Calendar dimensions to allow time-series analytics.

| Column Name | Data Type | Key Type | Description |
| :--- | :--- | :--- | :--- |
| **DateKey** | Integer | Primary Key | YYYYMMDD formatted key (e.g. 20110901). |
| **Date** | Date | - | Standard calendar date. |
| **Year** | Integer | - | Calendar Year. |
| **Quarter** | Integer | - | Calendar Quarter (1 to 4). |
| **Month** | Integer | - | Calendar Month (1 to 12). |
| **MonthName** | Text | - | Full month name (e.g. September). |
| **Day** | Integer | - | Day of the month. |
| **DayOfWeek** | Integer | - | Day index of the week (1=Monday, 7=Sunday). |
| **DayName** | Text | - | Day name (e.g. Monday). |
| **WeekOfYear** | Integer | - | ISO week number of the year. |
