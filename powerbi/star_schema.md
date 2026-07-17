# Star Schema Design: Retail CLV Analytics

To support fast, scalable querying in Power BI, the exported datasets are structured as a standard **Star Schema**. The center is the transaction fact table, connected to three dimension tables.

## Star Schema Diagram

```mermaid
erDiagram
    dim_customers ||--o{ fact_transactions : "1 : N (CustomerKey)"
    dim_products ||--o{ fact_transactions : "1 : N (ProductKey)"
    dim_date ||--o{ fact_transactions : "1 : N (DateKey)"

    fact_transactions {
        string InvoiceNo
        int DateKey FK
        int CustomerKey FK
        string ProductKey FK
        int Quantity
        float UnitPrice
        float Revenue
    }

    dim_customers {
        int CustomerKey PK
        float Total_Revenue
        int Total_Quantity
        int Unique_Products
        int Order_Count
        int Recency
        int Recency_Days
        int Customer_Tenure
        int Frequency
        float AOV
        float Return_Rate
        float Avg_Days_Between
        string Country
        string Segment
        float Predicted_CLV
        string CLV_Category
        string Recommended_Action
        string Recommendation_Explanation
        string Priority_Level
    }

    dim_products {
        string ProductKey PK
        string ProductName
    }

    dim_date {
        int DateKey PK
        date Date
        int Year
        int Quarter
        int Month
        string MonthName
        int Day
        int DayOfWeek
        string DayName
        int WeekOfYear
    }
```

## Relationships Details

1. **`dim_customers` to `fact_transactions`**:
   * **Key**: `dim_customers.CustomerKey` (1) $\rightarrow$ `fact_transactions.CustomerKey` (*)
   * **Cardinality**: One-to-Many
   * **Cross-filter direction**: Single (dim_customers filters fact_transactions)

2. **`dim_products` to `fact_transactions`**:
   * **Key**: `dim_products.ProductKey` (1) $\rightarrow$ `fact_transactions.ProductKey` (*)
   * **Cardinality**: One-to-Many
   * **Cross-filter direction**: Single (dim_products filters fact_transactions)

3. **`dim_date` to `fact_transactions`**:
   * **Key**: `dim_date.DateKey` (1) $\rightarrow$ `fact_transactions.DateKey` (*)
   * **Cardinality**: One-to-Many
   * **Cross-filter direction**: Single (dim_date filters fact_transactions)
