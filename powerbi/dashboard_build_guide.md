# Power BI Dashboard Build Guide: Retail CLV Analytics

This guide provides step-by-step instructions to rebuild the **Retail Customer Lifetime Value Analytics** interactive dashboard in Power BI Desktop.

---

## Step 1: Import CSV Tables
Open Power BI Desktop, click **Get Data** $\rightarrow$ **Text/CSV**, and import the following 4 files located in the `powerbi/` directory:

1. `fact_transactions.csv`
2. `dim_customers.csv`
3. `dim_products.csv`
4. `dim_date.csv`

---

## Step 2: Configure Schema Relationships
Navigate to the **Model View** tab. Ensure Power BI has mapped relationships as follows, or manually create them (use **1-to-many** relationships, **Single** filter direction):

* **Relationship 1**: Link `dim_customers.CustomerKey` (1) to `fact_transactions.CustomerKey` (*)
* **Relationship 2**: Link `dim_products.ProductKey` (1) to `fact_transactions.ProductKey` (*)
* **Relationship 3**: Link `dim_date.DateKey` (1) to `fact_transactions.DateKey` (*)

---

## Step 3: Validate Columns & Formatting
In the **Data View** tab, check the data types and formatting of these specific columns:

* **`fact_transactions`**:
  * `Revenue` $\rightarrow$ Currency ($) or (£)
  * `UnitPrice` $\rightarrow$ Currency ($) or (£)
  * `Quantity` $\rightarrow$ Whole number
* **`dim_customers`**:
  * `CustomerKey` $\rightarrow$ Set "Summarize By" to **Don't Summarize**
  * `Total_Revenue` $\rightarrow$ Currency
  * `AOV` $\rightarrow$ Currency
  * `Predicted_CLV` $\rightarrow$ Currency
* **`dim_date`**:
  * `Date` $\rightarrow$ Date/Time format (`YYYY-MM-DD`)
  * `DateKey` $\rightarrow$ Set "Summarize By" to **Don't Summarize**

---

## Step 4: Add DAX Measures
Create a blank table named `_Measures` or add the measures directly to `fact_transactions` using the copyable formulas from `dax_measures.md`.

---

## Step 5: Build Report Pages

### Page 1: Executive Overview
A high-level view of sales and active customer counts.

* **KPI Cards (Top of page)**:
  * Total Revenue: `[Total Revenue]`
  * Customer Count: `[Total Customers]`
  * Order Count: `[Total Orders]`
  * Average Order Value: `[Average Order Value]`
* **Visual 1 (Line Chart)**: Monthly revenue trend.
  * Axis: `dim_date.MonthName` (sorted chronologically) or `dim_date.Date`
  * Values: `[Total Revenue]`
* **Visual 2 (Bar Chart)**: Revenue by country (Top 10).
  * Axis: `dim_customers.Country`
  * Values: `[Total Revenue]`
* **Slicers (Filter Panel)**:
  * Country (`dim_customers.Country`)
  * Segment (`dim_customers.Segment`)

### Page 2: Customer Segmentation & RFM
Deep-dive into the RFM customer categories.

* **Visual 1 (Donut Chart)**: Customers by Segment.
  * Legend: `dim_customers.Segment`
  * Values: Count of `CustomerKey`
* **Visual 2 (Column Chart)**: Revenue by Segment.
  * Axis: `dim_customers.Segment`
  * Values: `[Total Revenue]`
* **Visual 3 (Matrix Grid)**: Segment Profiles.
  * Rows: `dim_customers.Segment`
  * Columns / Values:
    * `[Total Customers]`
    * `[Total Revenue]`
    * Average of `dim_customers.Recency_Days`
    * Average of `dim_customers.Frequency`
    * Average of `dim_customers.AOV`

### Page 3: Customer Lifetime Value Predictions
Analytics of the ML prediction values.

* **Visual 1 (KPI Card)**: Total Predicted CLV: `[Predicted_CLV]`
* **Visual 2 (KPI Card)**: Average Predicted CLV: `[Average Predicted CLV]`
* **Visual 3 (Bar Chart)**: Average Predicted CLV by Segment.
  * Axis: `dim_customers.Segment`
  * Values: Average of `dim_customers.Predicted_CLV`
* **Visual 4 (Scatter Plot)**: Actual vs Predicted Revenue (for validation).
  * X-Axis: `dim_customers.Predicted_CLV`
  * Y-Axis: `dim_customers.Total_Revenue` (or `dim_customers.Target_Revenue` if showing prediction window results)
  * Details: `dim_customers.CustomerKey`

### Page 4: Retention Opportunities
Actionable list of customers at risk.

* **KPI Card**: `[At-Risk High-Value Customers Count]`
* **Visual 1 (Table Visual)**: At-Risk customer list.
  * Columns:
    * `dim_customers.CustomerKey`
    * `dim_customers.Segment`
    * `dim_customers.Total_Revenue` (Historical Spend)
    * `dim_customers.Predicted_CLV` (Future Potential)
    * `dim_customers.Recommended_Action`
    * `dim_customers.Priority_Level`
  * Filter: Set a visual filter on the table where `dim_customers.Priority_Level` is **Critical** or **High**.
* **Slicers**:
  * CLV Category (`dim_customers.CLV_Category`)
  * Recommended Action (`dim_customers.Recommended_Action`)

---

## Step 6: Validation Checks
After completing the setup, verify that:
1. Total Customer Count matches exactly **3,359** (the observation cohort size).
2. The total net revenue matches exactly the sum of the `fact_transactions.Revenue` column.
3. Filtering by `Country = United Kingdom` updates all visuals appropriately.
